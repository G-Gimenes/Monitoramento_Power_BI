
# Power BI Refresh Monitor 🚀

## About
Este projeto realiza a **coleta automática de métricas de refresh de datasets do Power BI**, armazenando os resultados em **Oracle** e integrando com ferramentas de monitoramento e visualização como **Zabbix** e **Streamlit**.

A solução foi projetada para garantir **monitoramento confiável**, **alertas automáticos** e **rastreabilidade histórica** dos refreshes, utilizando **AIFlow** para **agendamentos e triggers automáticos de coleta de dados**.

---

## Funcionalidades Principais
- 🔄 Coleta do **último refresh** de cada dataset
- 🏢 Identificação de **Workspace** e **Dataset**
- 📅 Registro da **data/hora do refresh**
- 📊 Status do refresh:
  - Completed
  - Failed
  - Em andamento
- ❌ Registro da **última mensagem de erro**
- 🚫 Exclusão automática do **Usage Metrics Report**
- 🗄️ Persistência dos dados em **Oracle** outros bancos tambem podem ser utilizados
- 📡 Integração com **Zabbix** para alertas
- 📈 Possibilidade de visualização via **Streamlit**
- ⏱️ Execução automática via **AIFlow (agendamentos e triggers)**

---

## Arquitetura da Solução

```text
Power BI REST API
        |
        v
 Script Python (AIFlow Trigger)
        |
        v
   Banco Oracle
        |
        +--> Zabbix (Alertas)
        |
        +--> Streamlit / Power BI (Visualização)
```

---

## Tecnologias Utilizadas
- **Python 3.11+**
- **Power BI REST API**
- **Oracle Database**
- **AIFlow** (orquestração, agendamento e automações)
- **Zabbix**
- **Streamlit**
- Bibliotecas Python:
  - requests
  - oracledb
  - datetime
  - unicodedata

---

## Regras de Negócio
- Ignora os workspaces:
  - Homologação
  - Painel (Teste)
- Ignora o dataset:
  - Usage Metrics Report
- Caso o status seja `Unknown`, é tratado como **Em andamento**
- Caso o refresh falhe sem mensagem de erro, assume:
  > *Falha ao atualizar o modelo semântico*
- Ajuste automático de fuso horário para **UTC-4 (Cuiabá)**

---

## Estrutura da Tabela Oracle

Tabela: `Seu nome de preferencia`

| Campo         | Tipo        | Descrição |
|--------------|------------|-----------|
| NOME         | VARCHAR    | Nome do Dataset |
| WORKSPACE    | VARCHAR    | Nome do Workspace |
| DATA_ANALISE | TIMESTAMP  | Data/hora do refresh |
| STATUS       | VARCHAR    | Status do refresh |
| ERRO_MSG     | VARCHAR    | Mensagem de erro |

---

## Execução Manual

```bash
python collect_powerbi_metrics.py
```

---

## Execução Automatizada (AIFlow)
O fluxo é configurado no **AIFlow** para:
- Agendamento periódico (ex: a cada 30 minutos ou 1 hora)
- Triggers automáticos
- Reexecução em caso de falha
- Centralização de logs

---
## Preview painel de monitoramento:
<img width="1929" height="865" alt="{B8DA3327-C628-4448-A382-5799F5148F3D}" src="https://github.com/user-attachments/assets/731c9f4f-d464-4ff5-9c95-c29de1224f9d" />

## Status do Projeto
✅ Em produção  
🔄 Monitoramento contínuo  
📈 Escalável para novos dashboards e alertas  

