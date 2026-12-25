# rig-view

Painel compartilhável de rig de mineração: temperatura, watts, fan e
hashrate de cada placa, mais hashrate e ganho estimado da Kryptex, no
celular de qualquer pessoa que instale o agente na própria rig.

Projeto separado do painel pessoal do dono. Nada aqui altera overclock,
flight sheet do minerador principal, pool ou carteira: o agente é
somente leitura.

## Como funciona

1. **Agente** (`agente/rigview-agent.py`): roda na rig, lê as placas com
   `nvidia-smi` e o hashrate na API pública da Kryptex, e envia um resumo
   a cada 60 segundos para o servidor, identificado pelo código da conta.
2. **Servidor** (`servidor/servidor.py`): recebe os resumos, guarda o
   último estado e o histórico curto de cada conta e serve o aplicativo.
3. **Aplicativo** (`app/index.html`): página única instalável (PWA). A
   pessoa entra com o código da conta e vê só a própria rig.

## Passo a passo na flight sheet (HiveOS)

Objetivo: adicionar o agente como **segundo minerador** na flight sheet
que já está em uso, sem tocar no minerador principal.

1. Abra o HiveOS e entre na sua fazenda.
2. No menu lateral, clique em **Flight Sheets**.
3. Encontre a flight sheet que a sua rig usa hoje e clique no ícone de
   **editar** (lápis) dela. Não crie uma nova: o agente entra na mesma.
4. Na tela de edição, desça até a lista de mineradores. O primeiro é o
   seu minerador atual (por exemplo SRBMiner). **Não altere nada nele**:
   nem pool, nem carteira, nem template, nem overclock.
5. Clique em **Add miner** (adicionar minerador). Uma segunda entrada de
   minerador aparece abaixo da primeira.
6. No campo **Miner** da segunda entrada, escolha **Custom**.
7. Preencha os campos do minerador customizado assim:
   - **Miner name**: `rigview-agent`
   - **Installation URL**: copie e cole exatamente este endereço, sem
     espaços no início ou no fim:

     ```
     https://rig-view.onrender.com/agente/rigview-agent.tar.gz
     ```
   - **Hash algorithm**: deixe o valor que o HiveOS já trouxer
     selecionado; o agente não minera, só lê dados.
   - **Wallet and worker template**: `%WAL%.%WORKER_NAME%`
   - **Pool URL**: copie e cole exatamente este endereço:

     ```
     stratum+tcp://localhost:0
     ```

     O agente não conecta em pool nenhuma; esse endereço é só para o
     HiveOS aceitar salvar, porque o campo é obrigatório. Com o campo
     em branco, o HiveOS recusa com o erro "The given data was invalid".
   - **Extra config arguments**: `--conta "SEU_CODIGO" --kryptex "SEU_USUARIO_KRYPTEX"`
     Os únicos trechos que você muda são os que estão **entre aspas**:
     troque `"SEU_CODIGO"` pelo código da sua conta no rig-view e
     `"SEU_USUARIO_KRYPTEX"` pelo nome de conta que você usa na Kryptex
     (o mesmo que aparece no seu worker, sem senha). **Ao trocar, retire
     as aspas**: o resultado fica, por exemplo,
     `--conta abc123 --kryptex meuusuario`, sem aspas em nada.
   Exemplo de como os campos ficam preenchidos:

   ![Exemplo do minerador customizado preenchido](docs/exemplo-minerador-customizado.svg)

8. Clique em **Apply** ou **Save** para salvar a flight sheet.
9. Volte para a lista de workers, selecione a sua rig e aplique a flight
   sheet editada (botão de foguete / **Run** na flight sheet).
10. Aguarde cerca de 2 minutos: o minerador principal reinicia uma vez
    por causa da troca de flight sheet e volta a minerar; o agente sobe
    junto e começa a enviar os dados.
11. Abra o aplicativo rig-view no celular, entre com o seu código de
    conta e confira: placas com temperatura, watts e fan, hashrate e
    ganho estimado. Se aparecer "sem dados", aguarde mais 1 minuto e
    atualize a página.
12. Para remover: edite a flight sheet, exclua a segunda entrada
    (`rigview-agent`), salve e reaplique. O minerador principal não é
    afetado.

Observações:
- O agente é somente leitura: não muda overclock, não reinicia
  minerador, não conecta em pool e não pede senha de nada.
- O código da conta identifica a sua rig no servidor; não compartilhe.
- Se a sua rig não usa HiveOS, o agente também roda direto com
  `python3 rigview-agent.py --conta SEU_CODIGO --kryptex SEU_USUARIO`.

## Estado

Protótipo em construção (25/12/2026): agente, servidor e aplicativo
mínimos para teste com duas rigs antes de qualquer abertura pública.

## Servidor de teste: Oracle Cloud Always Free

Decisão do dono (25/12/2026): testar já na Oracle Cloud, gratuita para
sempre, em vez de serviço que dorme. A VM Always Free (Arm, 2 OCPU,
12 GB) sobra para este servidor.

Passo a passo para o dono criar a VM:
1. Criar conta em cloud.oracle.com (pede cartão para validação; os
   recursos Always Free não são cobrados).
2. No console: Compute > Instances > Create instance.
3. Nome: `rig-view`. Imagem: Ubuntu 24.04. Shape: Ampere A1 (Always
   Free eligible), 2 OCPU e 12 GB.
4. Gerar e baixar a chave SSH quando o console oferecer; guardar o
   arquivo, ele é a única forma de entrar na VM.
5. Criar a instância e anotar o IP público.
6. Em Networking > Virtual Cloud Network > Security Lists, liberar
   entrada TCP na porta 8090 (origem 0.0.0.0/0) para o teste.
7. Entrar por SSH com a chave e rodar o instalador:
   `curl -fsSL https://raw.githubusercontent.com/arcanjobranco/rig-view/main/servidor/instalar-oracle.sh | bash`
   (repositório privado exige acesso; alternativa: copiar o script).
8. Conferir no navegador: `http://IP_DA_VM:8090/` deve abrir o aplicativo.

Observações: a Oracle pode retomar VM Always Free ociosa por 7 dias;
com agentes enviando a cada minuto, a VM não fica ociosa. HTTPS com
domínio próprio entra antes de abrir para outras pessoas; no teste
fechado, IP e porta bastam.

## Servidor de teste: Render (decisão final, 25/12/2026)

A Oracle Cloud no Brasil passou a exigir CNPJ no cadastro gratuito.
Decisão do dono: testar no Render, gratuito, sem cartão e sem CNPJ.
O serviço dorme após 15 min sem tráfego; com agentes enviando a cada
minuto, ele permanece acordado. O histórico em arquivo se perde se o
serviço dormir ou reiniciar — aceitável no teste, a corrigir com banco
de dados antes de abrir para outras pessoas.

Passo a passo para o dono subir no Render:
1. Criar conta gratuita em render.com (pode entrar com o GitHub).
2. No painel: New > Blueprint, conectar o repositório `rig-view`.
   O arquivo `render.yaml` na raiz já descreve o serviço.
3. Confirmar a criação do serviço `rig-view` no plano Free e aguardar
   o primeiro deploy terminar (alguns minutos).
4. Anotar o endereço público, no formato `https://rig-view-xxxx.onrender.com`.
5. Abrir o endereço no navegador: deve aparecer o aplicativo rig-view.
6. Passar o endereço para configurar o agente nas rigs de teste.

## Criação de conta

O código da conta nasce no aplicativo: a pessoa informa o usuário da
Kryptex, toca em "Criar minha conta" e o servidor gera um código
aleatório (`rv-` + 10 caracteres), mostrando na tela a linha pronta
para colar no Extra config arguments da flight sheet. O código é a
chave da conta: quem o tem vê a rig; não compartilhar.
