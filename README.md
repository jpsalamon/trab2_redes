**Sistema de Streaming de Áudio via Socket TCP**

Implementação de uma aplicação Cliente-Servidor para transmissão de áudio via rede utilizando sockets TCP em Python. O sistema suporta streaming de arquivos de áudio (.wav) e transmissão de voz em tempo real, com controle de fluxo, bufferização e autenticação de usuários.

**Funcionalidades**

Arquitetura Multithread: Gerenciamento de múltiplos clientes simultâneos sem bloqueio do servidor.

**Modos de Transmissão:**

- Streaming de Arquivo: Leitura e envio de arquivos .wav.

- Tempo Real: Captura e transmissão do áudio do microfone do servidor (modo stream ao vivo). 

**Controle de Fluxo:** Implementação de comandos de Play, Pause, Resume e Stop.

**Interface Gráfica:** Cliente com interface desenvolvida em tkinter.

**Autenticação:** Validação de credenciais baseada em arquivo JSON.

**Segurança:** Criptografia de dados via operação XOR.

**Resiliência:** Tratamento de desconexão abrupta e bufferização no cliente para prevenção de underrun.

**Pré-requisitos**

- Python 3 instalado.

- Biblioteca pyaudio para manipulação de entrada e saída de som.

**Instalação de bibliotecas**

sudo apt-get install python3-pyaudio portaudio19-dev

**Estrutura do Projeto**

- trabservidor.py: Script do servidor. Gerencia conexões, captura de áudio e leitura de arquivos.

- newCliente.py: Script do cliente. Gerencia a interface gráfica, buffer de áudio e reprodução.

- usuarios.json: Banco de dados de usuários e senhas.

- playlist.json: Lista de arquivos de áudio disponíveis.

- *.wav: Arquivos de áudio para teste (devem estar no mesmo diretório do servidor).

**Execução**

A ordem de execução é estrita: o servidor deve estar ativo antes da conexão dos clientes.

1. Iniciar o Servidor

No terminal, execute:

python3 trabservidor.py

O servidor iniciará na porta 65433.

2. Iniciar o Cliente

Em outro terminal, execute:

python3 newCliente.py

**Roteiro de Teste**

- Autenticação: Utilize as credenciais padrão (ex: Usuário admin, Senha admin123) presentes em usuarios.json.

- Streaming de Arquivo: Após o login, selecione um arquivo da lista e clique em "REPRODUZIR".

- Transmissão ao Vivo: Selecione a opção "[AO VIVO]" para receber o áudio do microfone do servidor.

- Controles: Verifique a interrupção e retomada do áudio utilizando os botões "PAUSE", "RESUME" e "STOP".

- Concorrência: Execute múltiplas instâncias do cliente simultaneamente para validar o suporte a múltiplos usuários.

- Tratamento de Erros: Interrompa o servidor durante uma transmissão para verificar o fechamento seguro da interface do cliente e faça autenticação de usuários inexistentes.
