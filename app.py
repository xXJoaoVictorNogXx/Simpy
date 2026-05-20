import streamlit as st
import simpy
import random
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Simulador UNDB", layout="wide")

st.title("📊 Simulador de Fila M/M/1 - Portal UNDB")
st.markdown("Avaliação de gargalos na solicitação de Provas Substitutivas.")


st.sidebar.header("⚙️ Parâmetros da Simulação")

lambda_pico = st.sidebar.slider("Taxa de Chegada (λ) - Alunos/min", min_value=1.0, max_value=40.0, value=18.0, step=1.0)
mu_login = st.sidebar.slider("Capacidade Login (μ1) - Acessos/min", min_value=10.0, max_value=100.0, value=60.0, step=5.0)
mu_req = st.sidebar.slider("Capacidade Requerimento (μ2) - Acessos/min", min_value=5.0, max_value=50.0, value=20.0, step=1.0)
tempo_simulacao = st.sidebar.slider("Tempo Simulado (minutos)", min_value=60, max_value=600, value=240, step=60)

# MOTOR DO SIMPY (FUNÇÃO)

def executar_simulacao(lam, m1, m2, t_sim):
    dados = []
    
    def aluno_processo(env, nome, serv_login, serv_request):
        chegada = env.now
        
        # FASE 1: LOGIN
        with serv_login.request() as req1:
            yield req1
            yield env.timeout(random.expovariate(m1))
            
        # FASE 2: REQUERIMENTO (GARGALO)
        chegada_req = env.now
        with serv_request.request() as req2:
            yield req2
            inicio_servico = env.now
            yield env.timeout(random.expovariate(m2))
            
            espera = inicio_servico - chegada_req
            tempo_total = env.now - chegada
            
            dados.append({
                "Aluno": nome,
                "Minuto de Chegada": round(chegada, 2),
                "Espera na Fila (min)": round(espera, 2),
                "Tempo Total no Sistema (min)": round(tempo_total, 2)
            })

    def gerador(env):
        i = 1
        while True:
            yield env.timeout(random.expovariate(lam))
            env.process(aluno_processo(env, f"Aluno {i}", s1, s2))
            i += 1

    env = simpy.Environment()
    s1 = simpy.Resource(env, capacity=1)
    s2 = simpy.Resource(env, capacity=1)
    env.process(gerador(env))
    env.run(until=t_sim)
    
    return pd.DataFrame(dados)

# RENDERIZAÇÃO NA TELA

if st.sidebar.button("🚀 Rodar Simulação"):
    with st.spinner("Simulando rede de filas..."):
        df_resultados = executar_simulacao(lambda_pico, mu_login, mu_req, tempo_simulacao)
    
    st.success("Simulação concluída com sucesso!")
    
    # KPIs (Métricas Resumo)
    col1, col2, col3, col4 = st.columns(4)
    
    total_alunos = len(df_resultados)
    tempo_medio_espera = df_resultados["Espera na Fila (min)"].mean()
    tempo_max_espera = df_resultados["Espera na Fila (min)"].max()
    saturacao = lambda_pico / mu_req
    
    col1.metric("Alunos Processados", f"{total_alunos}")
    col2.metric("Tempo Médio de Espera", f"{tempo_medio_espera:.2f} min")
    col3.metric("Pico Máximo de Fila", f"{tempo_max_espera:.2f} min")
    
    # Formatação de Cor para Saturação (Maior que 1 é problema)
    delta_color = "normal" if saturacao < 1 else "inverse"
    col4.metric("Nível de Saturação (ρ)", f"{saturacao:.2f}", 
                "Alerta: Sistema Sobrecargado!" if saturacao >= 1 else "Sistema Estável", 
                delta_color=delta_color)

    st.divider()

    # Gráfico Visual
    st.subheader("📈 Crescimento da Fila ao Longo do Tempo")
    fig = px.scatter(df_resultados, x="Minuto de Chegada", y="Espera na Fila (min)", 
                     color="Espera na Fila (min)", color_continuous_scale="Reds",
                     title="Atraso gerado pelo servidor de Banco de Dados")
    st.plotly_chart(fig, use_container_width=True)

    # Tabela de Dados e Download
    st.subheader("📋 Tabela de Registros")
    st.dataframe(df_resultados, use_container_width=True)
    
    csv = df_resultados.to_csv(index=False).encode('utf-8')
    st.download_button(label="📥 Baixar dados em CSV", data=csv, file_name='simulacao_undb.csv', mime='text/csv')

else:
    st.info("Ajuste os parâmetros na barra lateral e clique em 'Rodar Simulação' para gerar os dados.")