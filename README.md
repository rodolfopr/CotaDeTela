SIMILARIDADE POR COSSENO DE SINOPSES DE FILMES BRASILEIROS EXIBIDOS ENTRE 2015 E 2025
============================================================

Aplicação prática da Similaridade por Cosseno para recomendação de filmes com base na similaridade de sinopse. A base de dados foi feita a partir de filmes brasileiros exibidos entre 2015 e 2025.

Trabalho acadêmico junto à disciplina 'Álgebra Linear' do Curso de Ciência de Dados da FATEC Rubens Lara - Baixada Santista, ministrada pelo Professor Alexandre Garcia de Oliveira.

Alunos: Rodolfo Peres Rodrigues e Leonardo dos Santos Fernandez

ESTRUTURA
------------------------------------------------------------

    ├── app.py                        roda o recomendador
    ├── requirements.txt              bibliotecas necessárias
    ├── README.md                     texto de instruções (este que lê)
    ├── core/                         scripts para análise de similaridade
    ├── data/                         datasets       
    ├── data_etl/                     pipeline de produção dos datasets
    ├── tests/                        testes para configuração da análise de similaridade
    └── ui/                           scripts de interface do usuário
      

USO ON-LINE
------------------------------------------------------------

Acesse:

    https://similaridade-cosseno-cd2-leonardoerodolfo.streamlit.app

USO LOCAL
------------------------------------------------------------

Faça o download:

    python -m pip install -r requirements.txt

    streamlit run app.py

Abre em http://localhost:8501

FONTES DOS DADOS
------------------------------------------------------------

Dados abertos da ANCINE:

https://dados.ancine.gov.br/dados-abertos/bilheteria-diaria-obras-por-exibidoras-csv.zip

TMDb - The Movie Database:

"Base de dados online, gratuita e colaborativa sobre o cinema mundial e a televisão, que reúne informações detalhadas sobre filmes, séries de televisão, produções para streaming, atores, diretores, roteiristas, equipe técnica e empresas do setor audiovisual." (Wikipedia)

A partir do TMDb foram obtidas as sinopses e imagens de capa dos filmes.
