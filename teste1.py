import streamlit as st
import math

def custo_votos(n):
    """Retorna o custo total para n votos."""
    if n <= 1: return 0
    return 2 * n * (n - 1)

def custo_proximo_voto(votos_atuais):
    """Se eu tenho n votos, quanto custa comprar o próximo? (4 em 4)"""
    return votos_atuais * 4

def df_para_votos(df_disponivel):
    """Calcula o máximo de votos que um montante de DF consegue comprar."""
    if df_disponivel <= 0: return 1
    n = (2 + math.sqrt(4 + 8 * df_disponivel)) / 4
    return math.floor(n)

def otimizar_tres_pautas(total_df, n_players):
    # 1. Divide igualitariamente
    alloc = [total_df // n_players] * n_players
    for i in range(total_df % n_players): alloc[i] += 1
        
    votos = [[1, 1, 1] for _ in range(n_players)] # [Pauta 1, Pauta 2, Pauta 3]
    gastos = [0] * n_players
    
    # 2. Compra os votos máximos de forma independente e isola os gastos
    for i in range(n_players):
        saldo = alloc[i]
        
        v1 = df_para_votos(saldo)
        saldo -= custo_votos(v1)
        
        v2 = df_para_votos(saldo)
        saldo -= custo_votos(v2)
        
        v3 = df_para_votos(saldo)
        saldo -= custo_votos(v3)
        
        votos[i] = [v1, v2, v3]
        gastos[i] = custo_votos(v1) + custo_votos(v2) + custo_votos(v3)
        
    # 3. Cria o "Pote Global" com o troco de todo mundo
    free_pool = total_df - sum(gastos)
    for i in range(n_players):
        alloc[i] = gastos[i] # A meta do jogador agora é exatamente o que ele conseguiu gastar
        
    # 4. Fase Cata-Sobras (Prioridade: Pauta 1 > Pauta 2 > Pauta 3)
    while free_pool > 0:
        comprou_algo = False
        
        for pauta_idx in range(3):
            melhor_jogador = -1
            menor_custo = float('inf')
            
            # Procura o voto mais barato entre todos os jogadores nesta pauta
            for i in range(n_players):
                custo = custo_proximo_voto(votos[i][pauta_idx])
                if custo < menor_custo and custo <= free_pool:
                    menor_custo = custo
                    melhor_jogador = i
                    
            if melhor_jogador != -1:
                # Compra o voto extra usando o pote global!
                free_pool -= menor_custo
                alloc[melhor_jogador] += menor_custo
                votos[melhor_jogador][pauta_idx] += 1
                comprou_algo = True
                break # Volta a checar desde a Pauta 1 se dá pra comprar algo lá
                
        if not comprou_algo:
            break # Não dá pra comprar mais nada em lugar nenhum
            
    # O lixo absoluto que sobrou fica com o Player de índice 0 (tanto faz quem carrega o resto)
    alloc[0] += free_pool
    return alloc, votos, free_pool

def calcular_transferencias_otimizadas(jogadores_dict, metas_array):
    # Organiza para quem tem mais DF receber a meta mais alta (minimiza transferências)
    nomes_ord = sorted(jogadores_dict.keys(), key=lambda k: jogadores_dict[k], reverse=True)
    metas_ord = sorted(metas_array, reverse=True)
    
    metas = {nomes_ord[i]: metas_ord[i] for i in range(len(nomes_ord))}
    
    doadores = {nome: val - metas[nome] for nome, val in jogadores_dict.items() if val > metas[nome]}
    recebedores = {nome: metas[nome] - val for nome, val in jogadores_dict.items() if val < metas[nome]}
    
    instrucoes = []
    for d_nome in list(doadores.keys()):
        for r_nome in list(recebedores.keys()):
            d_val = doadores[d_nome]
            r_val = recebedores[r_nome]
            if d_val <= 0: break
            if r_val <= 0: continue
            
            transf = min(d_val, r_val)
            instrucoes.append(f"➡️ **{d_nome}** envia **{transf} DF** para **{r_nome}**")
            doadores[d_nome] -= transf
            recebedores[r_nome] -= transf
            
    return metas, instrucoes

# --- INTERFACE ---
st.set_page_config(page_title="Civ 6: World Congress", layout="centered")
st.title("🏛️ Otimizador de Congresso 3")

modo = st.radio("Formato do Time:", ["2v2", "3v3", "4v4", "5v5"], index=1, horizontal=True)
n_players = int(modo[0])

st.subheader("Favores Diplomáticos Atuais")
cols = st.columns(n_players)
dados_jogadores = {}

for i in range(n_players):
    with cols[i]:
        nome = st.text_input(f"Player {i+1}:", value=f"P{i+1}", key=f"n{i}")
        valor = st.number_input(f"DF:", min_value=0, step=1, key=f"v{i}")
        dados_jogadores[nome] = valor

if st.button("Calcular Estratégia Otimizada", use_container_width=True):
    total_df = sum(dados_jogadores.values())
    alocacao_final, painel_votos, sobra = otimizar_tres_pautas(total_df, n_players)
    metas_finais, ordens = calcular_transferencias_otimizadas(dados_jogadores, alocacao_final)
    
    st.divider()
    
    # Exibe a distribuição de votos
    st.subheader("🎯 Quantos votos cada um deve dar")
    cols_votos = st.columns(n_players)
    # Reordenamos o painel de votos para bater com quem pegou cada meta
    nomes_ordenados = sorted(dados_jogadores.keys(), key=lambda k: dados_jogadores[k], reverse=True)
    
    for i, nome in enumerate(nomes_ordenados):
        v1, v2, v3 = painel_votos[i]
        with cols_votos[i]:
            st.markdown(f"**{nome}**")
            st.caption(f"Fica com: {metas_finais[nome]} DF")
            st.write(f"🥇 Pauta 1: **{v1}**")
            st.write(f"🥈 Pauta 2: **{v2}**")
            st.write(f"🥉 Pauta 3: **{v3}**")

    st.divider()

    # Exibe as transferências
    st.subheader("📋 Logística de Trocas")
    if ordens:
        for linha in ordens:
            st.info(linha)
    else:
        st.success("✅ Nenhuma troca necessária, o time já está equilibrado!")

    if sobra > 0:
        st.warning(f"Atenção: Sobraram **{sobra} DF** mortos que não compram nenhum voto.")