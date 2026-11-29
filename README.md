# Restaurante-Bisteca-na-Pedra

Projeto de trabalho extencionista da faculdade 2º semestre

Sistema web de controle de estoque para o restaurante Bisteca na Pedra.

## O que o sistema faz

- **Início:** produtos em falta, com estoque baixo, vencidos ou perto de vencer.
- **Estoque:** cadastro, edição e exclusão de insumos, com registro de entrada, saída e perda.
- **Pratos:** cadastro de pratos com preço e dos ingredientes que cada um usa.
- **Relatórios:** consumo do mês, comparação com o mês anterior, sugestão de compra, perdas e histórico por dia.
- **Login:** acesso protegido por senha, pedida de novo ao fechar o navegador ou após 10 minutos sem uso. O site pede aos buscadores para não ser listado.

## Tecnologias

| Parte | Tecnologia |
|---|---|
| Telas | HTML, CSS e JavaScript |
| Servidor | Python com Flask |
| Banco de dados | SQLite no computador, Turso na internet |
| Hospedagem | Vercel |

## Como rodar no seu computador

Precisa do Python 3.12 ou mais novo.

```bash
pip install -r requirements.txt
python -m src.database.dados_exemplo
python app.py
```

Depois abra <http://127.0.0.1:5000>.

O segundo comando cria o banco e preenche com dados de exemplo. Ele não mexe em um banco que já tenha dados.

## Configuração (arquivo `.env`)

Sem o arquivo `.env`, o sistema usa o banco local e não pede senha. Para usar o banco da internet ou testar o login, copie `.env.exemplo` para `.env` e preencha:

| Nome | Para que serve |
|---|---|
| `TURSO_DATABASE_URL` | Endereço do banco no Turso |
| `TURSO_AUTH_TOKEN` | Chave de acesso ao banco |
| `APP_SENHA` | Senha da tela de login |
| `SECRET_KEY` | Texto secreto e aleatório que protege o login |

**Nunca envie o `.env` para o GitHub.**

Atenção: com o Turso configurado, o que você fizer no computador altera o banco da internet.

## Como publicar na Vercel

1. Entre em <https://vercel.com> com o GitHub e importe este repositório.
2. Em *Environment Variables*, cadastre os quatro nomes da tabela acima.
3. Clique em *Deploy*.

O arquivo `vercel.json` coloca o servidor em São Paulo (`gru1`), a mesma região do banco. Sem `APP_SENHA` e `SECRET_KEY`, o site publicado fica fechado.

O plano gratuito da Vercel (Hobby) é apenas para uso não comercial.

## Dados de exemplo

```bash
python -m src.database.dados_exemplo            # preenche só se estiver vazio
python -m src.database.dados_exemplo --apagar   # APAGA tudo e preenche de novo
```

As validades e o histórico são calculados a partir do dia em que o comando é rodado.

## Pastas

```
app.py              rotas do servidor
index.html          tela de Início
pages/              demais telas
js/                 código das telas
css/                estilo
src/                regras do sistema (login, relatórios, datas)
src/database/       acesso ao banco e estrutura das tabelas
```

## Rotas da API

| Rota | Métodos |
|---|---|
| `/api/resumo` | GET |
| `/api/relatorios` | GET |
| `/api/insumos` | GET, POST |
| `/api/insumos/<id>` | PUT, DELETE |
| `/api/insumos/<id>/entrada`, `/saida`, `/perda` | POST |
| `/api/pratos` | GET, POST |
| `/api/pratos/<id>` | GET, PUT, DELETE |
| `/api/pratos/<id>/ingredientes` | POST |
| `/api/pratos/<id>/ingredientes/<id>` | PUT, DELETE |

## Limitação conhecida

Vender um prato ainda não desconta os ingredientes do estoque. A saída é registrada manualmente.
