# Data Engineering Pipeline

**Laboratório de engenharia de dados — ETL, qualidade, idempotência e rastreabilidade**

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white) ![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white) ![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white) [![CI](https://github.com/eniohenrique/data-engineering-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/eniohenrique/data-engineering-pipeline/actions/workflows/ci.yml)


## Demonstração online | Live demo

[**Acessar demonstração interativa**](https://enio-henrique-portfolio.enio-henrique12.chatgpt.site/demo.html?project=data) · [Portfólio profissional](https://enio-henrique-portfolio.enio-henrique12.chatgpt.site)

A demo executa validação, deduplicação, quarentena e auditoria em memória a partir de um CSV sintético editável. Clique em Executar ETL novamente para verificar a idempotência. A implementação web não conecta ao SQLite; o pipeline original é executado localmente pelas instruções abaixo.

![Screenshot real da demonstração web](docs/demo.jpg)

### Arquitetura da versão web

```mermaid
flowchart LR
 A[CSV editável] --> B[Parser e validação JS]
 B --> C{Registro válido?}
 C -->|Sim| D[Map de pedidos e deduplicação]
 C -->|Não ou conflito| E[Quarentena em memória]
 D --> F[Dashboard e auditoria]
 E --> F
```

A arquitetura original do laboratório está documentada abaixo.

Projeto independente de portfólio que simula a ingestão de pedidos fictícios. O objetivo é demonstrar controles de qualidade, detecção de duplicidade, tratamento de registros inválidos e auditoria de processamento.

## Arquitetura

```mermaid
flowchart LR
    A[CSV sintético] --> B[Leitura e validação de esquema]
    B --> C[Normalização e validação]
    C --> D{Registro válido?}
    D -->|Sim| E[Verificação de duplicidade]
    E -->|Novo| F[(SQLite: orders)]
    E -->|Igual| G[Contador de duplicados]
    E -->|Conflito| H[(SQLite: rejected)]
    D -->|Não| H
    F --> I[(Auditoria: runs)]
    G --> I
    H --> I
```

## Funcionalidades

- Validação de cabeçalhos e campos; normalização de datas e regiões.
- Valores monetários armazenados em centavos inteiros.
- Carga transacional em SQLite, com consultas parametrizadas.
- Idempotência dos pedidos e da quarentena no reprocessamento do mesmo arquivo.
- Detecção de conflito para identificador já existente com dados divergentes.
- Quarentena com hash do arquivo, linha, razão e conteúdo original.
- Métricas e logs de cada execução, incluindo identificador de rastreamento.
- Testes automatizados e configuração de CI via GitHub Actions.

## Execução local

Python 3.12 recomendado; sem dependências externas:

```bash
git clone https://github.com/eniohenrique/data-engineering-pipeline.git
cd data-engineering-pipeline
python pipeline.py
python pipeline.py
python -m unittest -v
```

Resultados obtidos nos testes com a amostra:

| Execução | Inseridos | Duplicados | Rejeitados |
| --- | ---: | ---: | ---: |
| Primeira | 3 | 1 | 3 |
| Reprocessamento | 0 | 4 | 3 |

A base `output/pipeline.db` contém três pedidos válidos, três registros únicos de quarentena e dois registros de auditoria após essas duas execuções.

## Consultas para validação

```sql
SELECT region, COUNT(*) AS pedidos, SUM(amount_cents) AS total_centavos
FROM orders GROUP BY region ORDER BY region;

SELECT line_no, reason FROM rejected ORDER BY line_no;
SELECT run_id, inserted, duplicate, rejected FROM runs;
```

## Docker

```bash
docker build -t data-engineering-pipeline .
docker run --rm data-engineering-pipeline
```

Para persistir a base entre containers, monte um volume gravável em `/app/output`. O Dockerfile foi preparado, mas o build da imagem não foi executado nesta revisão.

## Estrutura do repositório

- `pipeline.py` — processamento ETL.
- `data/orders.csv` — conjunto de dados integralmente fictício.
- `test_pipeline.py` — quatro testes de transformação, validação e reprocessamento.
- `Dockerfile` — definição de container.
- `.github/workflows/ci.yml` — teste e execução automatizados.

## Evolução planejada

- Integrar Apache NiFi para orquestração visual de ingestão e retentativas.
- Adicionar PostgreSQL como destino de dados.
- Expor métricas de execução e alertas de qualidade.

Nesta versão, o fluxo é executado em Python e SQLite; NiFi e PostgreSQL ainda não estão implementados. Os quatro testes e o reprocessamento foram executados localmente. Não utiliza dados ou códigos corporativos.

## English

An independent data engineering lab using synthetic order data. It demonstrates transactional ETL, schema and row validation, idempotent processing, dead-letter/quarantine storage, run-level audit logs, and automated tests.
