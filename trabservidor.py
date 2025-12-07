import socket
import select
import threading
import time
import wave
import pyaudio
import json

# Configurações do servidor
HOST = '0.0.0.0'
PORT = 65433
PACKAGE_SIZE = 4096
CHAVE = 42 

def processar_dados(dados, chave):
    return bytes([b ^ chave for b in dados])

# Variáveis Globais para o Rádio
ID_PACOTE_AO_VIVO = 0 
LOCK_RADIO = threading.Lock()
BUFFER_AO_VIVO = b'' 
STREAMING_ATIVO = False

def iniciar_microfone_servidor():
    global BUFFER_AO_VIVO, ID_PACOTE_AO_VIVO, STREAMING_ATIVO
    
    # Inicia normalmente, sem esconder logs
    p = pyaudio.PyAudio()
    
    try:
        stream = p.open(format=pyaudio.paInt16, channels=1, rate=44100, input=True, frames_per_buffer=PACKAGE_SIZE)
        STREAMING_ATIVO = True
        print("[SISTEMA] 🎙 Microfone ATIVADO.")
        while True:
            try:
                dados = stream.read(PACKAGE_SIZE, exception_on_overflow=False)
                with LOCK_RADIO:
                    BUFFER_AO_VIVO = dados
                    ID_PACOTE_AO_VIVO += 1
                
                # Mantido o sleep para qualidade do áudio
                time.sleep(0.001)
                
            except Exception as e:
                print(f"[ERRO MIC] {e}")
                break
    except Exception as e:
        print(f"[ERRO CRÍTICO] Mic falhou: {e}")
        STREAMING_ATIVO = False

def ler_lista_musicas():
    try:
        with open('playlist.json', 'r') as arquivo:
            lista = json.load(arquivo)
            # ADICIONA O "AO VIVO" NA LISTA MANUALMENTE
            lista.insert(0, "[AO VIVO]") 
            return lista
    except:
        return ["[AO VIVO]"]

def handle_client(client_socket, client_address):
    print(f'Nova conexão de {client_address}')
    
    # === BLOCO DE AUTENTICAÇÃO ===
    try:
        raw_auth = client_socket.recv(1024)
        if not raw_auth: return
        auth_decoded = processar_dados(raw_auth, CHAVE).decode().strip()
        
        if ":" in auth_decoded:
            usuario, senha = auth_decoded.split(":", 1)
            try:
                with open('usuarios.json', 'r') as f: db_usuarios = json.load(f)
            except: db_usuarios = {}

            if db_usuarios.get(usuario) == senha:
                print(f"[{client_address}] LOGIN OK: {usuario}")
                client_socket.send(processar_dados("OK".encode(), CHAVE))
            else:
                print(f"[{client_address}] LOGIN FALHOU.")
                client_socket.send(processar_dados("ERRO".encode(), CHAVE))
                print(f'{client_address} desconectou-se!')
                client_socket.close(); return
        else:
            print(f'{client_address} desconectou-se!')
            client_socket.close(); return
    except:
        print(f'{client_address} desconectou-se!')
        client_socket.close(); return
    # === FIM AUTENTICAÇÃO ===

    try:
        lista = ler_lista_musicas()
        client_socket.send(json.dumps(lista).encode())
        while True:
            try:
                # [RECEBE] Dados criptografados
                raw_msg = client_socket.recv(1024)
                if not raw_msg: break
                
                message_decoded = processar_dados(raw_msg, CHAVE).decode().strip()
                
                # --- PROTEÇÃO DE LÓGICA DO SERVIDOR ---
                try:
                    idx_escolhido = int(message_decoded)
                    if idx_escolhido == 0: break
                    
                    # Verifica se o índice existe na lista para não dar crash
                    if idx_escolhido < 1 or idx_escolhido > len(lista):
                        continue 
                        
                    musica_escolhida = lista[idx_escolhido-1]
                except ValueError:
                    # Se receber lixo que não é número, ignora e continua
                    continue
                # --------------------------------------

                print(f"[{client_address}] Pediu: {musica_escolhida}")

                # MODO AO VIVO
                if musica_escolhida == "[AO VIVO]":
                    print(f"[{client_address}] 🎙 Rádio Ao Vivo")
                    
                    info_texto = f"1,2,44100,{2*10**9}" 
                    client_socket.send(processar_dados(info_texto.ljust(100).encode(), CHAVE))
                    
                    ultimo_id_enviado = 0
                    parar = False
                    
                    while not parar:
                        lista_leitura, _, _ = select.select([client_socket], [], [], 0.0)
                        if len(lista_leitura) > 0:
                            try:
                                raw_cmd = client_socket.recv(1024)
                                if not raw_cmd: parar = True
                                else:
                                    cmd = processar_dados(raw_cmd, CHAVE).decode()
                                    if 's' in cmd: parar = True
                            except: parar = True
                        
                        if ID_PACOTE_AO_VIVO > ultimo_id_enviado:
                            dados_radio = None
                            with LOCK_RADIO:
                                dados_radio = BUFFER_AO_VIVO
                                ultimo_id_enviado = ID_PACOTE_AO_VIVO
                            
                            if dados_radio:
                                try:
                                    client_socket.send(processar_dados(dados_radio, CHAVE))
                                except: parar = True
                        else:
                            time.sleep(0.001)

                else: # MODO ARQUIVO
                    try:
                        wf = wave.open(musica_escolhida, 'rb')
                        canais = wf.getnchannels()
                        largura = wf.getsampwidth()
                        taxa = wf.getframerate()
                        total_frames = wf.getnframes()
                        tamanho_bytes = total_frames * largura * canais

                        cabecalho = f"{canais},{largura},{taxa},{tamanho_bytes}"
                        client_socket.send(processar_dados(cabecalho.ljust(100).encode(), CHAVE))
                        
                        bytes_enviados = 0
                        tocando = True; parar = False

                        while bytes_enviados < tamanho_bytes:
                            r, _, _ = select.select([client_socket], [], [], 0.0)
                            if r:
                                raw_cmd = client_socket.recv(1024)
                                cmd = processar_dados(raw_cmd, CHAVE).decode().lower()
                                if 'p' in cmd: tocando = False
                                elif 'r' in cmd: tocando = True
                                elif 's' in cmd: parar = True; break
                            
                            if tocando:
                                data = wf.readframes(PACKAGE_SIZE)
                                if not data: break
                                try:
                                    client_socket.send(processar_dados(data, CHAVE))
                                    bytes_enviados += len(data)
                                except: break
                            else: time.sleep(0.1)
                        wf.close()
                    except FileNotFoundError:
                        client_socket.send(processar_dados("fim".ljust(100).encode(), CHAVE))

            except ConnectionResetError: break
            except Exception as e: 
                print(f"Erro conexão: {e}")
                break
    finally:
        print(f'{client_address} desconectou-se!')
        client_socket.close()

if __name__ == '__main__':
    servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    servidor.bind((HOST, PORT))
    servidor.listen(5)
    
    t_mic = threading.Thread(target=iniciar_microfone_servidor)
    t_mic.daemon = True; t_mic.start()

    print(f"SERVER ON {HOST}:{PORT}")
    while True:
        try:
            conn, addr = servidor.accept()
            t = threading.Thread(target=handle_client, args=(conn, addr))
            t.daemon = True; t.start()
        except: break