import simpy
import random
import pandas as pd

# =============================================================================
# PARÂMETROS CALIBRADOS VIA DEVTOOLS (UNDB)
# =============================================================================

# Nó 1: Autenticação (Login) 
E_S1 = 1.0 / 60         
MU1 = 1.0 / E_S1        

# Nó 2: Solicitação de Substitutiva 
E_S2 = 3.0 / 60         
MU2 = 1.0 / E_S2        

# Cenário de Pico (ex: ÚLTIMO DIA de solicitação)
LAMBDA_PICO = 18.0      # Chegam 18 alunos por minuto (Sistema quase no limite)
T_SIMULACAO = 480       # Simula um período de 8 horas (480 minutos)

dados_finais = []

def aluno_processo(env, nome, serv_login, serv_request, mu1, mu2):
    chegada = env.now
    
    # --- FASE 1: LOGIN ---
    with serv_login.request() as req:
        yield req
        yield env.timeout(random.expovariate(mu1))
        
    # --- FASE 2: SOLICITAÇÃO DE PROVA ---
    chegada_no_2 = env.now
    with serv_request.request() as req:
        yield req
        inicio_servico_2 = env.now
        
        # Simula o processamento pesado da solicitação de substitutiva
        tempo_servico_2 = random.expovariate(mu2)
        yield env.timeout(tempo_servico_2)
        
        dados_finais.append({
            "Aluno": nome,
            "Chegada no Portal (min)": round(chegada, 4),
            "Fim do Login (min)": round(chegada_no_2, 4),
            "Espera na Fila da Solicitação (min)": round(inicio_servico_2 - chegada_no_2, 4),
            "Tempo Total Gasto no Sistema (min)": round(env.now - chegada, 4)
        })

def gerador_alunos(env, lam, serv_login, serv_request):
    i = 1
    while True:
        yield env.timeout(random.expovariate(lam))
        env.process(aluno_processo(env, f"Aluno_{i}", serv_login, serv_request, MU1, MU2))
        i += 1

# =============================================================================
# EXECUÇÃO DA SIMULAÇÃO
# =============================================================================
def main():
    print(f"Iniciando simulação de pico (Lambda={LAMBDA_PICO} alunos/min)...")
    
    # Prepara o ambiente do SimPy (AGORA COM O NOME CERTO DA BIBLIOTECA!)
    env = simpy.Environment()
    s1 = simpy.Resource(env, capacity=1)
    s2 = simpy.Resource(env, capacity=1)

    # Inicia o gerador de alunos
    env.process(gerador_alunos(env, LAMBDA_PICO, s1, s2))
    
    # Roda a simulação pelo tempo definido
    env.run(until=T_SIMULACAO)

    # Converte os dados coletados em um DataFrame e exporta para Excel
    print("Processando dados e gerando arquivo Excel...")
    df = pd.DataFrame(dados_finais)
    df.to_excel("simulacao_substitutiva_undb.xlsx", index=False)
    
    print("\n✅ Sucesso! Planilha 'simulacao_substitutiva_undb.xlsx' gerada na mesma pasta do script.")

if __name__ == "__main__":
    main()