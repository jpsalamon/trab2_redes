import socket
import pyaudio
import threading
import time
import os
import sys
from contextlib import contextmanager
import json

# Configurações
HOST = '127.0.0.1'
PORT = 65433
PACKAGE_SIZE = 4096
CHAVE = 42

def processar_dados(dados, chave):
    """Aplica a operação XOR (encripta/decripta)"""
    return bytes([b ^ chave for b in dados])

tocando = True
parar = False

def limpa_socket(client_socket):
    if not client_socket: return
    client_socket.settimeout(0.1)
    try:
        while True:
            d = client_socket.recv(8192)
            if not d: break
    except: pass
    finally: client_socket.settimeout(None)

def ouvir_musica(client_socket, stream, tamanho_total):
    global tocando, parar
    
    # Timeout mais tolerante
    client_socket.settimeout(10.0) 
    current_size = 0
    
    # === SISTEMA DE BUFFER (ANTI-TRAVAMENTO) ===
    BUFFER_ALVO = 10 
    buffer_interno = []
    pre_carregando = True 
    
    print(">>> Carregando buffer (Aguarde)...")
    
    while current_size < tamanho_total:
        if parar: break

        while not tocando:
            time.sleep(0.1) 
            if parar: break
        
        if parar: break

        read_size = PACKAGE_SIZE
        if tamanho_total <= current_size + PACKAGE_SIZE:
            read_size = tamanho_total - current_size
        
        try:
            data_encrypted = client_socket.recv(read_size)
            if not data_encrypted: break
            
            data_decrypted = processar_dados(data_encrypted, CHAVE)
            current_size += len(data_decrypted)
            
            if pre_carregando:
                buffer_interno.append(data_decrypted)
                if len(buffer_interno) >= BUFFER_ALVO:
                    pre_carregando = False
                    print(">>> Reproduzindo!")
                    # Solta o que acumulou
                    for chunk in buffer_interno:
                        stream.write(chunk)
                    buffer_interno = []
            else:
                # Toca direto
                stream.write(data_decrypted)
            
        except socket.timeout:
            print("Aviso: Buffer vazio, aguardando servidor...")
            continue
        except Exception as e:
            print(f"Erro na reprodução: {e}")
            break

    stream.stop_stream()
    stream.close()

def inicia_interacao(client_socket):
    global tocando, parar
    
    try:
        dados = client_socket.recv(4096).decode()
        if not dados: return
        lista = json.loads(dados)
    except:
        print("Erro ao carregar lista.")
        return

    while True:
        time.sleep(0.5)
        print("\n=== MENU ===")
        print("Digite '0' para fechar")
        for i, m in enumerate(lista, 1):
            print(str(i).ljust(2), m)
        
        try:
            entrada = input("Musica: ")
            if entrada == '0':
                break
            
            # --- PROTEÇÃO DE MENU (Não desconecta se errar) ---
            comando_int = int(entrada)
            if comando_int < 1 or comando_int > len(lista):
                print(">> Opção inválida. Tente novamente.")
                continue # Volta para o começo do loop
                
            print(f'Escolhido: {lista[comando_int-1]}')
            
        except ValueError:
            print(">> Entrada inválida! Digite apenas o número da música.")
            continue # Volta para o começo do loop
            
        # --- PROTEÇÃO DE QUEDA DE SERVIDOR ---
        try:
            client_socket.send(processar_dados(entrada.encode(), CHAVE))
            
            header_encrypted = client_socket.recv(100)
            if not header_encrypted:
                print(">> Conexão perdida com o servidor.")
                break
            
            header_raw = processar_dados(header_encrypted, CHAVE).decode().strip()
            
        except (ConnectionResetError, BrokenPipeError):
            print(">> O Servidor caiu ou foi desligado.")
            break # Encerra o cliente
        except Exception as e:
            print(f">> Erro de comunicação: {e}")
            break
            
        if header_raw == "fim" or not header_raw:
           print("Servidor não encontrou ou enviou fim.")
           limpa_socket(client_socket)
           continue
        
        try:
            partes_header = header_raw.split(',')
            channels = int(partes_header[0])
            width = int(partes_header[1])
            rate = int(partes_header[2])
            tamanho = int(partes_header[3])

            p = pyaudio.PyAudio()
                
            stream = p.open(format=p.get_format_from_width(width),
                            channels=channels,
                            rate=rate,
                            output=True,
                            frames_per_buffer=PACKAGE_SIZE)
            
            tocando = True; parar = False 
            
            musica_thread = threading.Thread(target=ouvir_musica, args=(client_socket, stream, tamanho))
            musica_thread.start()
            
            print("Comandos: r=resume, p=pause, s=stop")
            
            while musica_thread.is_alive():
                # Input protegido também durante a música
                try:
                    user_cmd = input("Comando >> ")
                    
                    if user_cmd == 'r':
                        tocando = True
                        client_socket.send(processar_dados('r'.encode(), CHAVE))
                    elif user_cmd == 'p':
                        tocando = False
                        client_socket.send(processar_dados('p'.encode(), CHAVE))
                    elif user_cmd == 's':
                        parar = True
                        client_socket.send(processar_dados('s'.encode(), CHAVE))
                        break 
                    else:
                        client_socket.send(processar_dados(user_cmd.encode(), CHAVE))
                except (ConnectionResetError, BrokenPipeError):
                    print(">> Servidor desconectou durante o comando.")
                    parar = True
                    break

            musica_thread.join()
            p.terminate()
            limpa_socket(client_socket)
            print("Fim da reprodução.")
            
        except ValueError:
            print(f"Erro header: {header_raw}")
            limpa_socket(client_socket)

def conectar():
    try:
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.connect((HOST, PORT))
        print(f'Conectado ao servidor {HOST}:{PORT}')
        
        print("--- ACESSO RESTRITO ---")
        user = input("Usuário: ")
        pw = input("Senha: ")
        
        try:
            credenciais = f"{user}:{pw}"
            client_socket.send(processar_dados(credenciais.encode(), CHAVE))
            
            resp_raw = client_socket.recv(1024)
            if not resp_raw: 
                print("Servidor fechou conexão no login.")
                return

            resp = processar_dados(resp_raw, CHAVE).decode()
            
            if resp == "OK":
                print(">> Login Sucesso!")
                inicia_interacao(client_socket)
            else:
                print(">> ERRO: Login inválido.")
        except ConnectionResetError:
             print("Servidor caiu durante o login.")
        
        client_socket.close()
    except ConnectionRefusedError:
        print("Não foi possível conectar ao servidor (Verifique se ele está ligado).")

if __name__ == "__main__":
    conectar()