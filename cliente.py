import socket
import pyaudio
import wave
import threading
import json
import time

# Configurações do servidor
HOST = '127.0.0.1'  # Endereço IP do servidor (localhost)
PORT = 65433        # Porta que o servidor vai escuta
PACKAGE_SIZE = 4096

def ouvir_musica(client_socket, stream, tamanho_total):
    # wf = wave.open(musica, "rb")
    # p = pyaudio.PyAudio()
    # stream = p.open(format=p.get_format_from_width(wf.getsampwidth()),
    #                 channels=wf.getnchannels(),
    #                 rate=wf.getframerate(),
    #                 output=True,
    #                 frames_per_buffer=PACKAGE_SIZE)
    client_socket.settimeout(4.0)
    read_size = PACKAGE_SIZE
    current_size = 0
    print("vamos flamengo")
    while current_size < tamanho_total:
        # if parar == 1:
        #     # while current_size < tamanho_total:
        #     #     if tamanho_total <= current_size + PACKAGE_SIZE:
        #     #         read_size = tamanho_total - current_size
        #     #     # print(read_size)
        #     #     data = client_socket.recv(read_size)
        #     #     # print(read_size)
        #     #     if not data:
        #     #         # print("nad nada")
        #     #         break
        #     #     current_size += len(data)
        #     break
        while not tocando:
            # print("a")
            continue
        if tamanho_total <= current_size + PACKAGE_SIZE:
            read_size = tamanho_total - current_size
        # print(read_size)
        data = client_socket.recv(read_size)
        # print(read_size)
        if not data:
            # print("nad nada")
            break
        current_size += len(data)
        stream.write(data)
        # print(read_size)

    parar = 1


    # data = wf.readframes(PACKAGE_SIZE)
    # while len(data) > 0:
    #     stream.write(data)
    #     data = wf.readframes(PACKAGE_SIZE)

    stream.stop_stream()
    stream.close()
    # p.terminate()

def inicia_ouvir(client_socket):
    global tocando
    global parar
    tocando = 1
    parar = 0
    while True:
        print("OIIIIIIIIIIII")
        comando = input()
        client_socket.send(comando.encode())
        response = client_socket.recv(100).decode() #header da mensagem com info. da musica
        if response == "fim":
           break
        else:
            p = pyaudio.PyAudio()
            partes_header = response.split(',')
            channels = int(partes_header[0])
            width = int(partes_header[1])
            rate = int(partes_header[2])
            tamanho = int(partes_header[3])

            stream = p.open(format=p.get_format_from_width(width),
                            channels=channels,
                            rate=rate,
                            output=True,
                            frames_per_buffer=PACKAGE_SIZE)
            tocando = 1
            musica_thread = threading.Thread(target=ouvir_musica, args=(client_socket, stream, tamanho))
            musica_thread.start()
            # ouvir_musica(client_socket, stream, tamanho)
            comando = 'r'
            while True:
                print("lendo teclado")
                if parar == 1:
                    print("parou")
                    break
                if comando == 'r':
                    tocando = 1
                elif comando == 'p':
                    tocando = 0
                elif comando == 's':
                    parar = 1
                print("lendo teclado2")
                
                comando = input()
            p.terminate()

            while not parar:
                continue

            # musica = open("musica.txt", "wb")
            # print("recebendo arquivo...")
            # total_size = int(response)
            # print(total_size)
            # time.sleep(4)
            # current_size = 0
            # read_size = PACKAGE_SIZE
            # while True:
            #     if total_size <= current_size + PACKAGE_SIZE:
            #         read_size = total_size - current_size
            #         print(read_size)
            #     response = client_socket.recv(read_size).decode('utf-8')
            #     print(response)
            #     print("sim")
            #     musica.write(response.encode())
            #     current_size += PACKAGE_SIZE
            #     # if response == "fim":
            #     if total_size <= current_size:
            #         print("finalizou recebendo")
            #         musica.close()
            #         break
            #     else:
            #         print("INSANO")
            print("arquivo processado!!")

        # print("printando arquivo")    
        # with open("musica.txt", "rb") as f:
        #     while (byte := f.read(1)):
        #             print(byte.decode())

        break
            
        print(response)


def conecta_servidor():
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    client_socket.connect((HOST, PORT))
    print(f'Conectado à host {HOST}')

    client_socket.send("Ai papai".encode())
    time.sleep(5)
    response = client_socket.recv(1024).decode()
    while True:
        print(f'resposta: {response}')
        if response == "sim":
            print("iniciando arquivo")
            inicia_ouvir(client_socket)
            break
    
    client_socket.close()
 
conecta_servidor()
# ouvir_musica("flamengo.wav")
    