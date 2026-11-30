# HelpDesk TI em microsserviços

> **Vídeo de demonstração:** https://youtu.be/BVNLW5MTWPQ

Sistema de chamados de TI. Este repositório é a versão em **microsserviços** do HelpDesk, que antes era um monólito (uma aplicação, um banco, uma implantação). Trabalho da disciplina de Arquitetura de Software (Prof. Filipe Cavalcante), conforme o [DESAFIO.md](DESAFIO.md).

## Arquitetura

```mermaid
flowchart TB
    Tela[Tela do HelpDesk] --> Gateway[API Gateway :8000]
    Gateway -->|/auth, /usuarios| SU[Serviço de Usuários]
    Gateway -->|/ativos| SI[Serviço de Inventário]
    Gateway -->|/chamados, /notificacoes| SC[Serviço de Chamados]
    SC -->|HTTP + token| SU
    SC -->|HTTP + token| SI
    SU --> BU[(Banco de usuários)]
    SI --> BI[(Banco de inventário)]
    SC --> BC[(Banco de chamados e notificações)]
```

| Serviço | Responsabilidade | Banco |
|---|---|---|
| **gateway** | Único ponto de entrada (porta 8000). Serve a tela e encaminha cada rota ao serviço dono dela. Sem banco e sem regra de negócio. | nenhum |
| **usuarios** | Cadastro de usuários e login. É o único que **emite** tokens JWT. | próprio (SQLite, volume `dados_usuarios`) |
| **inventario** | Equipamentos (ativos). | próprio (SQLite, volume `dados_inventario`) |
| **chamados** | Chamados, comentários, SLA, painel e notificações. Chama Usuários e Inventário por HTTP. | próprio (SQLite, volume `dados_chamados`) |

Roteamento do gateway:

| Rota | Serviço |
|---|---|
| `/auth/*`, `/usuarios/*` | usuarios |
| `/ativos/*` | inventario |
| `/chamados/*`, `/notificacoes/*` | chamados |
| `/` (tela: `index.html`, `app.js`, `estilo.css`) | servida pelo próprio gateway |

## Como rodar

Pré-requisito: Docker com Docker Compose.

1. Copie o arquivo de configuração e defina o segredo dos tokens:

   ```
   copy .env.example .env
   ```

   Gere um segredo de 64 caracteres e coloque na linha `JWT_SEGREDO=` do `.env` (sem aspas e sem espaços). No PowerShell:

   ```
   $b = New-Object byte[] 32
   [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b)
   ($b | ForEach-Object { $_.ToString('x2') }) -join ''
   ```

   O `.env` **nunca** vai para o GitHub.

2. Suba tudo com um comando:

   ```
   docker compose up --build
   ```

   Para rodar em segundo plano, use `docker compose up --build -d` e confira com `docker compose ps`. Devem aparecer 4 contêineres no ar, e só o `gateway` publica porta (`127.0.0.1:8000`).

3. Abra <http://127.0.0.1:8000>.

Para parar: `docker compose down`.

### Contas de acesso (dados de exemplo)

Senha de todas: `Helpdesk2026`

| E-mail | Perfil | Para que usar |
|---|---|---|
| admin@empresa.com | administrador | tudo, inclusive cadastrar usuários |
| carla@empresa.com | técnica | fluxo completo (atribuir, mudar status) |
| diego@empresa.com | técnico | o mesmo que a Carla |
| ana@empresa.com | solicitante | ver as permissões (só vê os próprios chamados) |
| bruno@empresa.com | solicitante | o mesmo que a Ana (ela não vê os chamados dele) |

As contas só são criadas quando o sistema sobe com `DADOS_EXEMPLO=1` (o padrão), na primeira vez, com o banco vazio. Servem só para aula.

## Decisões tomadas

1. **Um banco por serviço.** Cada serviço tem o seu SQLite em um volume próprio. Nenhum lê ou grava no banco de outro.
2. **Chaves estrangeiras entre serviços deixaram de existir.** Em `chamados`, `solicitante_id`, `tecnico_id`, `ativo_id` e `autor_id` agora são números simples. O Chamados guarda só o id e pergunta ao serviço dono quando precisa dos dados. A única chave estrangeira que sobrou (`comentarios.chamado_id`) é dentro do mesmo serviço.
3. **Comunicação por HTTP com `httpx`, timeout de 3 segundos.** Ao abrir um chamado com equipamento, o Chamados faz `GET /ativos/{id}` no Inventário. Ao atribuir, ele consulta `GET /usuarios?perfil=tecnico` no Usuários e confere se o id está na lista. Essa rota já existia e confere existência e perfil em uma chamada só, então não foi preciso criar `GET /usuarios/{id}`.
4. **Tratamento de falhas.** Se o outro serviço cair, demorar ou responder com erro, o Chamados devolve **503** com mensagem clara. Se o equipamento não existir, devolve **404**. O gateway também devolve 503 se o serviço de destino não responder.
5. **Token validado em cada serviço, sem consultar o banco de usuários.** Só o Usuários emite tokens. Inventário e Chamados só conferem a assinatura com o `JWT_SEGREDO` compartilhado (e leem `id` e `perfil` de dentro do token). Chamados repassa o token do usuário nas chamadas aos outros serviços.
6. **Segredo compartilhado explícito.** Com `JWT_SEGREDO` vazio, cada serviço gerava um segredo aleatório diferente e o token de um era recusado pelo outro (401). O segredo agora vem do `.env`, nunca do código.
7. **Permissões por perfil mantidas.** O solicitante só vê, comenta e fecha os próprios chamados; técnico e admin veem todos, atribuem e mudam o status. SLA e transições de status continuam iguais às do monólito.
8. **Só o gateway fica exposto.** Os três serviços internos não publicam porta: só se falam pela rede interna do Docker, pelo nome (`http://usuarios:8000`).
9. **IP real no limite de tentativas de login.** O gateway repassa o `X-Forwarded-For` e o Usuários confia nele (`FORWARDED_ALLOW_IPS`). Sem isso, todas as requisições chegariam com o IP do gateway e o limite bloquearia todos os usuários juntos.
10. **Contêineres endurecidos.** `read_only`, `cap_drop: ALL`, `no-new-privileges` e usuário sem privilégios, como no monólito.
11. **Notificações ficaram dentro do Chamados.** Separá-las com fila de eventos é o bônus, que não foi feito. Os pontos de troca estão marcados no código com o comentário `# vira evento ... (bônus)`.

## O que mudou em relação ao monólito

**Ficou melhor**
- Cada serviço pode ser alterado, testado e publicado sozinho.
- Uma falha fica isolada: com o Inventário parado, a lista de chamados e a abertura de chamados sem equipamento continuam funcionando.
- Os serviços internos não ficam acessíveis de fora.

**Ficou mais difícil**
- Toda chamada entre serviços passa pela rede e pode demorar ou falhar, então é preciso timeout e tratamento de erro.
- Não há mais chave estrangeira nem transação entre serviços. Os ids de exemplo (usuários e equipamentos) precisam ficar combinados entre os serviços.
- O segredo dos tokens precisa ser configurado de forma explícita e igual em todos.
- Se um usuário for desativado, o token dele continua valendo até expirar (60 minutos), porque os outros serviços só confiam na assinatura.
- O gateway é um ponto único de falha.

## Testando a falha de um serviço

```
docker compose stop inventario
```

- A lista de chamados continua funcionando (200).
- Abrir um chamado **com** equipamento devolve **503** em cerca de 3 segundos, com a mensagem de que o serviço de Inventário está indisponível.
- Abrir um chamado **sem** equipamento continua funcionando (201).

```
docker compose start inventario
```

## Estrutura do repositório

```
docker-compose.yml        # gateway + usuarios + inventario + chamados
.env.example              # modelo de configuração (o .env real não vai para o GitHub)
servicos/
  gateway/                # API Gateway (FastAPI + httpx) e a tela em app/web
  usuarios/               # login, emissão de tokens e cadastro de usuários
  inventario/             # equipamentos
  chamados/               # chamados, comentários, SLA, painel e notificações
app/, Dockerfile, ...     # código original do monólito, mantido como referência (não usado pelo compose)
```

## Histórico

O trabalho foi feito em etapas, uma por commit: Usuários, Inventário, Chamados e, por fim, o API Gateway com o fechamento das portas dos serviços.

## Limitações conhecidas

- Bônus não implementados: serviço de Notificações com fila de eventos, testes por serviço no GitHub Actions e rota de saúde em todos os serviços.
