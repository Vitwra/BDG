# Escolas, Setores Censitários e Hidrografia: Região de João Monlevade (MG)

Base de dados geográficos para PostGIS, elaborada para o exercício de **Coleta e Documentação de uma Base de Dados Geográficos** da disciplina **CSI803, Banco de Dados Geográficos** (UFOP, campus João Monlevade, prof. Bruno R. Monteiro).

**Autor(a):** Vitor Angelo dos Santos

## Descrição

Base com os setores censitários de cinco municípios de Minas Gerais (João Monlevade, Itabira, Bela Vista de Minas, Rio Piracicaba e São Gonçalo do Rio Abaixo), as escolas mapeadas no OpenStreetMap e os cursos d'água da região. Serve para analisar a distribuição espacial das escolas por setor censitário e sua proximidade a rios e córregos.

| Tabela | Geometria | Registros |
|---|---|---|
| `setor_censitario` | MultiPolygon | 414 |
| `escola` | Point | 48 |
| `curso_dagua` | MultiLineString | 366 |
| `municipio` (domínio) | sem geometria | 5 |
| `dependencia_administrativa` (domínio) | sem geometria | 3 |

Total: **828 feições espaciais**. SRID de todas as tabelas: **EPSG:4674 (SIRGAS 2000)**.

O dicionário completo está em [`DICIONARIO.md`](DICIONARIO.md) e o diagrama entidade-relacionamento em [`docs/der.png`](docs/der.png).

## Fontes e licenças

| Dado | Fonte | Coleta | Licença |
|---|---|---|---|
| Setores censitários | IBGE, Malha de Setores Censitários, Censo 2022 (`MG_setores_CD2022.gpkg`). https://www.ibge.gov.br/geociencias/organizacao-do-territorio/malhas-territoriais/26565-malhasde-setores-censitarios-divisoes-intramunicipais.html | 17/11/2026 | Dados públicos abertos do IBGE (Lei nº 12.527/2011, Lei de Acesso à Informação). Uso com citação da fonte: IBGE.|
| Escolas e cursos d'água | OpenStreetMap, via Overpass Turbo (https://overpass-turbo.eu) | 17/11/2026 | ODbL 1.0, © OpenStreetMap contributors |

Veja o arquivo [`LICENSE`](LICENSE).

## Requisitos

Versões usadas no teste de importação (banco limpo, Windows):

- **PostgreSQL 17.4**
- **PostGIS 3.7.0** (GEOS 3.15.0, PROJ 9.8.1)

Para reproduzir o tratamento (opcional): Python 3.11 com `geopandas`, `pyogrio`, `shapely`, `pandas` e `requests` (`pip install geopandas pyogrio shapely pandas requests`). Versões usadas: **[preencher com `pip list`]**.

## Como importar

O repositório já traz o SQL pronto. Não precisa de GDAL.

```bash
# 1. criar um banco limpo
createdb -U postgres -E UTF8 -T template0 bdg

# 2. criar extensão, tabelas, restrições e índices
psql -U postgres -d bdg -v ON_ERROR_STOP=1 -f sql/schema.sql

# 3. carregar os dados
psql -U postgres -d bdg -v ON_ERROR_STOP=1 -f sql/dados.sql
```

No Windows (CMD), antes de rodar, execute `set PGCLIENTENCODING=UTF8`. Se o `psql` não for reconhecido, adicione `C:\Program Files\PostgreSQL\17\bin` ao PATH.

### Conferência

```sql
SELECT 'municipio' AS tabela, count(*) FROM municipio
UNION ALL SELECT 'setor_censitario', count(*) FROM setor_censitario
UNION ALL SELECT 'escola', count(*) FROM escola
UNION ALL SELECT 'curso_dagua', count(*) FROM curso_dagua;
```

Resultado esperado: 5, 414, 48 e 366. O arquivo `sql/consultas.sql` traz as verificações de qualidade (geometrias válidas, coerência espacial) e uma consulta espacial de exemplo.

## Estrutura do repositório

```
├── README.md
├── DICIONARIO.md
├── LICENSE
├── sql/
│   ├── schema.sql        # extensão, tabelas, restrições, índices GiST
│   ├── dados.sql         # carga (INSERT com ST_GeomFromEWKT)
│   └── consultas.sql     # validações e consulta espacial de exemplo
├── dados/
│   ├── brutos/           # dados do OSM como coletados (o .gpkg do IBGE não vai ao GitHub)
│   └── tratados/         # GeoPackages prontos para gerar o SQL
├── scripts/              # recorte, tratamento e geração do SQL
└── docs/
    ├── der.mmd           # fonte do diagrama
    └── der.png           # diagrama entidade-relacionamento
```

## Como reproduzir o tratamento (opcional)

1. Baixe `MG_setores_CD2022.gpkg` na página do IBGE (link acima, "Malha de Setores Censitários – por UF", Minas Gerais, gpkg) e salve em `dados/brutos/`. O arquivo tem cerca de 175 MB e **não está no repositório** (limite de 100 MB do GitHub).
2. Rode `python scripts/recortar_setores.py` para gerar `dados/tratados/setor_censitario.gpkg` (414 setores).
3. No Overpass Turbo, execute as consultas abaixo e exporte como GeoJSON para `dados/brutos/`:

   **Escolas** (`osm_escolas.geojson`):
   ```
   [out:json][timeout:180];
   (
     area["name"="João Monlevade"]["boundary"="administrative"]["admin_level"="8"];
     area["name"="Itabira"]["boundary"="administrative"]["admin_level"="8"];
     area["name"="Bela Vista de Minas"]["boundary"="administrative"]["admin_level"="8"];
     area["name"="Rio Piracicaba"]["boundary"="administrative"]["admin_level"="8"];
     area["name"="São Gonçalo do Rio Abaixo"]["boundary"="administrative"]["admin_level"="8"];
   )->.a;
   nwr(area.a)["amenity"="school"];
   out center tags;
   ```

   **Rios**, uma consulta por município, trocando o nome (`osm_rios_<municipio>.geojson`):
   ```
   [out:json][timeout:120];
   area["name"="Itabira"]["boundary"="administrative"]["admin_level"="8"]->.a;
   way(area.a)["waterway"~"^(river|stream)$"];
   out geom tags;
   ```
4. Rode `python scripts/tratar_osm.py` (gera `escola.gpkg` e `curso_dagua.gpkg`) e depois `python scripts/gerar_dados_sql.py` (gera `sql/dados.sql`).

Como o OpenStreetMap muda o tempo todo, uma nova coleta trará números diferentes dos documentados.

## Limitações

Os principais limites da base estão em [`DICIONARIO.md`](DICIONARIO.md), seção 5. Em resumo: a esfera administrativa das escolas quase não é informada no OSM, a cobertura de escolas e rios é colaborativa e incompleta, e os trechos de rio não foram recortados pelos limites municipais.

## Como citar

> Vitor Angelo dos Santos. *Escolas, Setores Censitários e Hidrografia: Região de João Monlevade (MG)*. Base de dados geográficos para PostGIS. 2026. Disponível em: [URL DO REPOSITÓRIO]. Dados: IBGE (Malha de Setores Censitários, Censo 2022) e © OpenStreetMap contributors (ODbL), coletados em 17/11/2026.
