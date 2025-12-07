import json

def ler_lista_musicas():
    try:
        with open('playlist.json', 'r') as arquivo:
            lista = json.load(arquivo)
            # ADICIONA O "AO VIVO" NA LISTA MANUALMENTE
            lista.insert(0, "[AO VIVO]") 
            return lista
    except:
        return ["[AO VIVO]"]
    
lista = ler_lista_musicas()
for i, m in enumerate(lista, 1):
    # print(lista.index)
    print(str(i).ljust(2), m)
nm = int(input())
print(f'Escolhido: {lista[nm-1]}')