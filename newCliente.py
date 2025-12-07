import socket
import pyaudio
import threading
import time
import os
import sys
import json
import tkinter as tk
from tkinter import messagebox

# ==========================================================
# 1. CONFIGURAÇÕES E VARIÁVEIS GLOBAIS
# ==========================================================
HOST = '127.0.0.1'
PORT = 65433
PACKAGE_SIZE = 4096
CHAVE = 42

# Variáveis de Estado
client_socket = None
tocando = True
parar = False
lista_musicas = []
thread_audio = None

# Elementos da Interface
root = None
entry_user = None
entry_pass = None
listbox = None
lbl_status = None
frame_login = None
frame_player = None
btn_play = None  # <--- NOVA VARIÁVEL GLOBAL IMPORTANTE

# Cores
COR_FUNDO = "#121212"
COR_CARD = "#1e1e1e"
COR_TEXTO = "#e0e0e0"
COR_DESTAQUE = "#1db954"
COR_VERMELHO = "#e74c3c"
COR_AZUL = "#3498db"
COR_LARANJA = "#f39c12"
COR_LISTA_BG = "#282828"
COR_DESABILITADO = "#444444" # Cor para o botão travado

# ==========================================================
# 2. LÓGICA DE BACKEND
# ==========================================================

def processar_dados(dados, chave):
    return bytes([b ^ chave for b in dados])

def limpa_socket():
    global client_socket
    if not client_socket: return
    client_socket.settimeout(0.1)
    try:
        while True:
            d = client_socket.recv(8192)
            if not d: break
    except: pass
    finally: client_socket.settimeout(None)

def ouvir_musica(stream, tamanho_total):
    global tocando, parar, client_socket
    
    client_socket.settimeout(10.0)
    current_size = 0
    BUFFER_ALVO = 10 
    buffer_interno = []
    pre_carregando = True 
    
    print(">>> Thread de Áudio Iniciada")
    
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
            if not data_encrypted: 
                fechar_por_erro_thread()
                break
            
            data_decrypted = processar_dados(data_encrypted, CHAVE)
            current_size += len(data_decrypted)
            
            if pre_carregando:
                buffer_interno.append(data_decrypted)
                if len(buffer_interno) >= BUFFER_ALVO:
                    pre_carregando = False
                    for chunk in buffer_interno:
                        stream.write(chunk)
                    buffer_interno = []
            else:
                stream.write(data_decrypted)
            
        except socket.timeout:
            print("Aviso: Buffer vazio...")
            continue
        except Exception as e:
            print(f"Erro Crítico: {e}")
            fechar_por_erro_thread()
            break

    try:
        stream.stop_stream()
        stream.close()
    except: pass
    
    # === AQUI: SE A MÚSICA ACABAR SOZINHA, REATIVA O BOTÃO ===
    root.after(0, resetar_botao_play)
    print(">>> Thread de Áudio Finalizada")

def fechar_por_erro_thread():
    root.after(0, desligamento_emergencia)

def desligamento_emergencia():
    messagebox.showerror("Conexão Perdida", "O servidor caiu ou desconectou.")
    fechar_aplicacao()

# ==========================================================
# 3. FUNÇÕES DE INTERAÇÃO (BOTÕES)
# ==========================================================

def resetar_botao_play():
    """Reativa o botão de play para ser usado novamente"""
    if btn_play:
        btn_play.config(state=tk.NORMAL, bg=COR_DESTAQUE, text="▶ REPRODUZIR", cursor="hand2")

def cmd_login():
    global client_socket, lista_musicas
    user = entry_user.get()
    pw = entry_pass.get()

    try:
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.settimeout(5)
        client_socket.connect((HOST, PORT))
        client_socket.settimeout(None)
        
        credenciais = f"{user}:{pw}"
        client_socket.send(processar_dados(credenciais.encode(), CHAVE))
        
        resp_raw = client_socket.recv(1024)
        if not resp_raw: raise ConnectionResetError
        
        resp = processar_dados(resp_raw, CHAVE).decode()
        
        if resp == "OK":
            dados = client_socket.recv(4096).decode()
            if not dados: raise ConnectionResetError
            lista_musicas = json.loads(dados)
            configurar_tela_player()
        else:
            messagebox.showerror("Erro", "Login Inválido")
            client_socket.close()

    except Exception:
        messagebox.showerror("Erro", "Não foi possível conectar ao servidor.")

def cmd_tocar():
    global tocando, parar, thread_audio, client_socket
    
    try:
        selecao = listbox.curselection()
        if not selecao:
            messagebox.showwarning("Aviso", "Selecione uma música!")
            return

        # === DESABILITA O BOTÃO PLAY IMEDIATAMENTE ===
        btn_play.config(state=tk.DISABLED, bg=COR_DESABILITADO, text="⏳ TOCANDO...", cursor="arrow")

        idx = selecao[0]
        nome_musica = lista_musicas[idx]
        cmd_envio = str(idx + 1)
        
        parar = True
        time.sleep(0.2)
        parar = False
        tocando = True
        
        client_socket.send(processar_dados(cmd_envio.encode(), CHAVE))
        
        header_encrypted = client_socket.recv(100)
        if not header_encrypted: raise ConnectionResetError
        
        header_raw = processar_dados(header_encrypted, CHAVE).decode().strip()
        
        if header_raw == "fim" or not header_raw:
            messagebox.showerror("Erro", "Arquivo não encontrado.")
            limpa_socket()
            resetar_botao_play() # Reativa se der erro
            return

        partes = header_raw.split(',')
        p = pyaudio.PyAudio()
        stream = p.open(format=p.get_format_from_width(int(partes[1])),
                        channels=int(partes[0]), rate=int(partes[2]), 
                        output=True, frames_per_buffer=PACKAGE_SIZE)

        lbl_status.config(text=f"Reproduzindo: {nome_musica}", fg=COR_DESTAQUE)

        thread_audio = threading.Thread(target=ouvir_musica, args=(stream, int(partes[3])))
        thread_audio.daemon = True
        thread_audio.start()

    except Exception:
        desligamento_emergencia()

def cmd_pause():
    global tocando
    try:
        tocando = False
        client_socket.send(processar_dados('p'.encode(), CHAVE))
        lbl_status.config(text="Status: PAUSADO", fg=COR_LARANJA)
    except: desligamento_emergencia()

def cmd_resume():
    global tocando
    try:
        tocando = True
        client_socket.send(processar_dados('r'.encode(), CHAVE))
        lbl_status.config(text="Status: REPRODUZINDO", fg=COR_DESTAQUE)
    except: desligamento_emergencia()

def cmd_stop():
    global parar
    try:
        parar = True
        client_socket.send(processar_dados('s'.encode(), CHAVE))
        lbl_status.config(text="Status: PARADO", fg="#888")
        limpa_socket()
        
        # === REATIVA O BOTÃO PLAY ===
        resetar_botao_play()
        
    except: desligamento_emergencia()

def fechar_aplicacao():
    if client_socket:
        try:
            client_socket.send(processar_dados('0'.encode(), CHAVE))
        except: pass
        client_socket.close()
    root.destroy()
    sys.exit()

# ==========================================================
# 4. CONSTRUÇÃO DA INTERFACE
# ==========================================================

def criar_botao(pai, texto, cor, comando, width=None):
    btn = tk.Button(pai, text=texto, bg=cor, fg="white", 
                    font=("Segoe UI", 10, "bold"), relief="flat", 
                    bd=0, cursor="hand2", command=comando, width=width)
    
    # Só aplica hover se o botão não estiver desabilitado
    def entrar(e): 
        if btn['state'] == tk.NORMAL:
            btn.config(bg="#333333" if cor == COR_CARD else cor) 
            
    btn.bind("<Enter>", entrar)
    
    return btn

def configurar_tela_player():
    frame_login.pack_forget()
    frame_player.pack(fill=tk.BOTH, expand=True)
    
    listbox.delete(0, tk.END)
    for m in lista_musicas:
        icone = "🔴" if "AO VIVO" in m else "🎵"
        listbox.insert(tk.END, f" {icone}  {m}")

def iniciar_gui():
    global root, entry_user, entry_pass, listbox, lbl_status, frame_login, frame_player, btn_play
    
    root = tk.Tk()
    root.title("Audio Client")
    root.geometry("420x600")
    root.configure(bg=COR_FUNDO)
    root.protocol("WM_DELETE_WINDOW", fechar_aplicacao)

    # --- TELA DE LOGIN ---
    frame_login = tk.Frame(root, bg=COR_FUNDO)
    frame_login.pack(fill=tk.BOTH, expand=True, padx=40, pady=40)

    card = tk.Frame(frame_login, bg=COR_CARD, padx=20, pady=40)
    card.place(relx=0.5, rely=0.5, anchor="center", width=340)

    tk.Label(card, text="LOGIN", font=("Segoe UI", 24, "bold"), bg=COR_CARD, fg=COR_DESTAQUE).pack(pady=(0, 20))
    
    tk.Label(card, text="Usuário", bg=COR_CARD, fg="#aaa").pack(anchor="w")
    entry_user = tk.Entry(card, bg="#333", fg="white", relief="flat", font=("Segoe UI", 12))
    entry_user.pack(fill=tk.X, pady=(5, 15), ipady=5)

    tk.Label(card, text="Senha", bg=COR_CARD, fg="#aaa").pack(anchor="w")
    entry_pass = tk.Entry(card, show="•", bg="#333", fg="white", relief="flat", font=("Segoe UI", 12))
    entry_pass.pack(fill=tk.X, pady=(5, 25), ipady=5)

    criar_botao(card, "ENTRAR", COR_DESTAQUE, cmd_login).pack(fill=tk.X, ipady=5)

    # --- TELA DO PLAYER ---
    frame_player = tk.Frame(root, bg=COR_FUNDO)
    
    header = tk.Frame(frame_player, bg=COR_CARD, height=60)
    header.pack(fill=tk.X)
    header.pack_propagate(False)
    tk.Label(header, text="SERVER AUDIO", font=("Segoe UI", 12, "bold"), bg=COR_CARD, fg=COR_DESTAQUE).pack(side=tk.LEFT, padx=15)

    lbl_status = tk.Label(frame_player, text="Selecione uma música", fg="#888", bg=COR_FUNDO, font=("Segoe UI", 10))
    lbl_status.pack(pady=(20, 5))

    frame_lista = tk.Frame(frame_player, bg=COR_FUNDO)
    frame_lista.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
    
    listbox = tk.Listbox(frame_lista, bg=COR_LISTA_BG, fg="white", font=("Segoe UI", 11), 
                         height=10, relief="flat", selectbackground=COR_DESTAQUE, highlightthickness=0)
    listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    
    sb = tk.Scrollbar(frame_lista, orient="vertical", command=listbox.yview)
    sb.pack(side=tk.RIGHT, fill="y")
    listbox.config(yscrollcommand=sb.set)

    # Botão Play (Declarado como Global)
    btn_play = criar_botao(frame_player, "▶ REPRODUZIR", COR_DESTAQUE, cmd_tocar)
    btn_play.pack(fill=tk.X, padx=20, pady=10, ipady=5)

    frame_ctrl = tk.Frame(frame_player, bg=COR_FUNDO)
    frame_ctrl.pack(fill=tk.X, padx=20, pady=(0, 30))
    
    # Botões de controle
    criar_botao(frame_ctrl, "⏸ PAUSE", COR_LARANJA, cmd_pause, width=10).pack(side=tk.LEFT, padx=(0,5), expand=True, fill=tk.X)
    criar_botao(frame_ctrl, "⏯ RESUME", COR_AZUL, cmd_resume, width=10).pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)
    criar_botao(frame_ctrl, "⏹ STOP", COR_VERMELHO, cmd_stop, width=10).pack(side=tk.LEFT, padx=(5,0), expand=True, fill=tk.X)

    root.mainloop()

if __name__ == "__main__":
    iniciar_gui()