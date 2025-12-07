# Sistema de Streaming de Áudio via Socket TCP

## Descrição
Este projeto consiste na implementação de um sistema cliente-servidor para transmissão de áudio utilizando sockets TCP. O objetivo foi desenvolver uma solução que suporte tanto o streaming de arquivos de áudio (.wav) quanto a transmissão de voz em tempo real (microfone), aplicando conceitos de redes de computadores, programação concorrente (multithreading) e tratamento de fluxo de dados (bufferização).

## Tecnologias Utilizadas
* **Linguagem de programação:** Python 3
* **Bibliotecas:**
    * `socket`: Comunicação de rede via TCP/IP.
    * `threading`: Gerenciamento de múltiplas conexões e processos simultâneos.
    * `pyaudio`: Captura e reprodução de áudio.
    * `tkinter`: Interface gráfica do usuário.
    * `wave`: Leitura de arquivos de áudio .wav.
    * `json`: Persistência de dados de usuários e playlist.
    * `sys`, `time`: Utilitários de sistema e controle de fluxo.

## Como Executar

### Requisitos
* Python 3 instalado.
* Biblioteca `pyaudio` instalada.
    * **Linux (Ubuntu/Debian):** Requer a instalação prévia do PortAudio (`sudo apt-get install python3-pyaudio portaudio19-dev` `pip3 install pyaudio`).
    * **Windows:** Instalar via pip (`pip install pyaudio`).
* Biblioteca `tkinter` (geralmente nativa, mas pode exigir `sudo apt-get install python3-tk` no Linux).

### Instruções de Execução

1.  **Clone o repositório (ou extraia os arquivos):**
    Certifique-se de que os arquivos `trabservidor.py`, `newCliente.py`, `usuarios.json`, `playlist.json` e os arquivos `.wav` estejam na mesma pasta.

2.  **Execute o servidor:**
    ```bash
    python3 trabservidor.py
    ```
    *O servidor iniciará a escuta na porta 65433.*

3.  **Execute o cliente:**
    Abra um novo terminal para cada cliente que desejar conectar.
    ```bash
    python3 newCliente.py
    ```

## Como Testar

**⚠️ Aviso Importante: Pré-requisitos de Configuração**

Para o correto funcionamento do sistema, é mandatório observar os seguintes pontos antes da execução:

1.  **Ordem de Execução:** A ordem é **estrita**. O servidor deve estar ativo e em escuta **antes** que qualquer cliente tente se conectar.
2.  **Arquivos de Áudio:** Os arquivos de música (formato `.wav`) devem estar baixados e localizados no **mesmo diretório** do script do servidor.
3.  **Configuração da Playlist:** Os nomes exatos dos arquivos de áudio presentes na pasta devem estar listados no arquivo `playlist.json`.
4.  **Base de Usuários:** Certifique-se de que o arquivo `usuarios.json` existe no diretório e contém as credenciais (usuário e senha) devidamente cadastradas.

### Passo a Passo

1.  **Autenticação:** Ao iniciar o cliente, utilize as credenciais configuradas no arquivo `usuarios.json` (Exemplo: Usuário `admin`, Senha `admin123`).
2.  **Streaming de Arquivo:** Na lista de reprodução, selecione um arquivo de música e clique em "REPRODUZIR". O áudio deve iniciar após o carregamento do buffer.
3.  **Transmissão ao Vivo:** Selecione a opção "[AO VIVO]" na lista. Fale no microfone do computador onde o servidor está rodando para ouvir o áudio no cliente.
4.  **Controle de Fluxo:** Utilize os botões "PAUSE", "RESUME" e "STOP" para verificar a responsividade do sistema durante a reprodução.
5.  **Tratamento de Erros:** Interrompa o servidor durante uma transmissão para verificar o fechamento seguro da interface do cliente e faça autenticação de usuários inexistentes.

## Funcionalidades Implementadas
* Arquitetura Cliente-Servidor com suporte a múltiplos clientes simultâneos (Multithreading).
* Streaming de arquivos de áudio formato `.wav`.
* Streaming de áudio em tempo real (captura de microfone do servidor).
* Protocolo de aplicação customizado com criptografia simples (XOR) para ofuscação de dados.
* Sistema de autenticação de usuários via arquivo JSON.
* Interface gráfica utilizando Tkinter.
* Implementação de buffer no cliente para prevenção de "underrun" (travamento de áudio).
* Tratamento de desconexão abrupta (queda do servidor ou cliente).

## Possíveis Melhorias Futuras
* Implementação de chat de texto paralelo ao streaming de áudio.
* Controle de volume na interface do cliente.
