import streamlit as st
import pandas as pd

# Configuração da página do App
st.set_page_config(page_title="Precificador RF7 Store", page_icon="💰", layout="wide")

st.title("💰 Precificador Inteligente - RF7 Store")
st.markdown("---")

# --- BOTÃO VISUAL PARA CARREGAR A PLANILHA ---
st.info("👋 Olá! Para começar, suba a sua planilha do Excel clicando no botão abaixo.")
uploaded_file = st.file_uploader("Selecione o arquivo 'Planilha Precificação base para app.xlsx'", type=["xlsx"])

if uploaded_file is not None:
    try:
        # Lê a aba MARKETPLACES convertendo tudo para texto
        df = pd.read_excel(uploaded_file, sheet_name="MARKETPLACES", header=None).astype(str)
        df = df.replace('nan', '').replace('NaN', '').apply(lambda x: x.str.strip())
        
        # Encontra a linha dos canais (onde está MELI, SHOPEE, etc.)
        linha_canais_idx = None
        for idx, row in df.iterrows():
            if "MELI CLÁSSICO" in row.values or "SHOPEE" in row.values:
                linha_canais_idx = idx
                break
        
        if linha_canais_idx is not None:
            df.columns = df.iloc[linha_canais_idx]
            df_dados = df.iloc[linha_canais_idx + 1:].copy()
            df_dados = df_dados.rename(columns={df_dados.columns[2]: "NomeTaxa"})
            
            # Filtra os canais das colunas
            canais_disponiveis = [col for col in df_dados.columns if col and col not in ['', 'VARIÁVEIS', 'NomeTaxa', 'Preço de Custo do Produto']]
        else:
            st.error("Não localizamos a linha de canais na aba MARKETPLACES do seu arquivo.")
            st.stop()
            
        # --- PAINEL LATERAL: SEUS PARÂMETROS ---
        st.sidebar.header("📋 Parâmetros do Produto")
        custo_compra = st.sidebar.number_input("Custo de Compra (R$)", min_value=0.0, value=12.0, step=0.5)
        imposto_pct = st.sidebar.number_input("Imposto (%)", min_value=0.0, max_value=100.0, value=4.0, step=0.1) / 100
        margem_desejada = st.sidebar.number_input("Margem de Lucro Alvo (%)", min_value=0.0, max_value=100.0, value=20.0, step=1.0) / 100
        custo_embalagem_fixo = st.sidebar.number_input("Custo de Embalagem Fixo (R$)", min_value=0.0, value=1.00, step=0.10)

        # --- CORPO CENTRAL ---
        st.subheader("🛒 Escolha o Canal de Venda")
        canal_selecionado = st.selectbox("Selecione o Marketplace desejado:", canais_disponiveis)

        def buscar_taxa(nome_procurado, eh_porcentagem=False):
            try:
                linha = df_dados[df_dados["NomeTaxa"].str.contains(nome_procurado, case=False, na=False)]
                if not linha.empty:
                    val = linha[canal_selecionado].values[0]
                    if val == '': return 0.0
                    num = float(str(val).replace('%', '').replace('R$', '').replace(',', '.').strip())
                    return num / 100 if (eh_porcentagem and num > 1) else num
                return 0.0
            except:
                return 0.0

        # Puxa as taxas reais do Excel de forma dinâmica
        comissao_mkt = buscar_taxa("Comissão do Marketplace", eh_porcentagem=True)
        taxa_fixa = buscar_taxa("Taxa Fixa R$")
        frete_gratis = buscar_taxa("Valor de Frete Grátis")
        embalagem_pct = buscar_taxa("Embalagem Final", eh_porcentagem=True)

        # Lógica de precificação (Markup)
        total_porcentagens = imposto_pct + margem_desejada + comissao_mkt + embalagem_pct
        divisor_markup = 1 - total_porcentagens

        if divisor_markup <= 0:
            st.error("⚠️ A soma das porcentagens ultrapassa 100%. Reduza a margem alvo.")
        else:
            custos_diretos = custo_compra + custo_embalagem_fixo
            preco_sugerido = (custos_diretos + taxa_fixa + frete_gratis) / divisor_markup
            valor_comissao = preco_sugerido * comissao_mkt
            valor_imposto = preco_sugerido * imposto_pct
            valor_embalagem_pct = preco_sugerido * embalagem_pct
            lucro_liquido = preco_sugerido - custos_diretos - valor_comissao - valor_imposto - valor_embalagem_pct - taxa_fixa - frete_gratis
            margem_real = (lucro_liquido / preco_sugerido) * 100 if preco_sugerido > 0 else 0

            # Exibição dos resultados na tela
            st.markdown("### 📊 Resultado do Cálculo")
            c1, c2, c3 = st.columns(3)
            with c1: st.metric(label="Preço de Venda Recomendado", value=f"R$ {preco_sugerido:.2f}")
            with c2: st.metric(label="Lucro Líquido Real (R$)", value=f"R$ {lucro_liquido:.2f}")
            with c3: st.metric(label="Margem Líquida Real", value=f"{margem_real:.1f}%")

            st.markdown("---")
            with st.expander("🔍 Ver Abertura de Custos e Taxas Aplicadas"):
                col_a, col_b = st.columns(2)
                with col_a:
                    st.write(f"**Comissão do {canal_selecionado}:** {comissao_mkt*100:.1f}% (R$ {valor_comissao:.2f})")
                    st.write(f"**Taxa Fixa por Venda:** R$ {taxa_fixa:.2f}")
                    st.write(f"**Custo de Frete Embutido:** R$ {frete_gratis:.2f}")
                with col_b:
                    st.write(f"**Imposto ({imposto_pct*100:.1f}%):** R$ {valor_imposto:.2f}")
                    st.write(f"**Embalagem Variável ({embalagem_pct*100:.1f}%):** R$ {valor_embalagem_pct:.2f}")
                    st.write(f"**Custos Físicos (Compra + Caixa):** R$ {custos_diretos:.2f}")
    except Exception as e:
        st.error(f"Erro ao processar o arquivo: {e}")
else:
    st.warning("Aguardando o envio da planilha Excel para ativar os cálculos.")