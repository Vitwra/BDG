# Escolas, Setores Censitários e Hidrografia: Região de João Monlevade (MG)

Dicionário de dados da base `bdg` (PostgreSQL 17.4 / PostGIS 3.7.0).
Exercício de Coleta e Documentação de uma Base de Dados Geográficos, CSI803 (Banco de Dados Geográficos), UFOP/ICEA.

## 1. Visão geral da base

| Item | Conteúdo |
|---|---|
| **Título** | Escolas, Setores Censitários e Hidrografia: Região de João Monlevade (`bdg`) |
| **Descrição e finalidade** | Base com os setores censitários de cinco municípios de Minas Gerais, as escolas mapeadas no OpenStreetMap e os cursos d'água da região. Finalidade: apoiar análises da distribuição espacial das escolas por setor censitário e de sua proximidade a cursos d'água. |
| **Fontes** | **Setores censitários:** IBGE, Malha de Setores Censitários, Censo Demográfico 2022, arquivo `MG_setores_CD2022.gpkg` (https://www.ibge.gov.br/geociencias/organizacao-do-territorio/malhas-territoriais/26565-malhasde-setores-censitarios-divisoes-intramunicipais.html).<br>**Escolas e cursos d'água:** OpenStreetMap, extraídos pelo Overpass Turbo (https://overpass-turbo.eu). |
| **Data de coleta** | 17/11/2026 (todas as fontes). |
| **Versão do conjunto** | IBGE: Malha de Setores Censitários do Censo 2022. OSM: instantâneo de 17/11/2026 (sem versão numerada). |
| **Licença** | Dados públicos abertos do IBGE (Lei nº 12.527/2011, Lei de Acesso à Informação). Uso com citação da fonte: IBGE. OSM: ODbL 1.0, "© OpenStreetMap contributors" (https://www.openstreetmap.org/copyright). Ver `LICENSE`. |
| **Cobertura espacial** | Cinco municípios de MG: João Monlevade, Itabira, Bela Vista de Minas, Rio Piracicaba e São Gonçalo do Rio Abaixo (João Monlevade e seus vizinhos com divisa). |
| **Cobertura temporal** | Setores: Censo 2022. Escolas e rios: situação do OpenStreetMap em 17/11/2026. Não há série histórica. |
| **SRID e justificativa** | **EPSG:4674 (SIRGAS 2000)**, datum oficial do Brasil e o mesmo da malha do IBGE, o que evita reprojetar os setores. Comprimentos de rios foram calculados em EPSG:31983 (SIRGAS 2000 / UTM 23S), por ser um sistema em metros adequado à região. Distâncias nas consultas usam `geography`. |
| **Escala e precisão** | Setores: escala não informada nos metadados consultados. Segundo o IBGE, os limites urbanos seguem preferencialmente as faces de quadra e os rurais, referências físicas estáveis (estradas, rios, linhas de cumeada). OSM: dados colaborativos, precisão posicional variável (em geral de metros a dezenas de metros). |
| **Total de feições** | 828 (414 setores + 48 escolas + 366 trechos de curso d'água). |

### Tratamentos aplicados

1. **Setores:** filtro pelos códigos IBGE dos cinco municípios (`scripts/recortar_setores.py`): 414 setores lidos, 0 geometrias inválidas, 0 registros descartados. CRS de origem já era EPSG:4674. Todas as geometrias convertidas para `MultiPolygon`. Nomes de colunas em minúsculas.
2. **Escolas** (`scripts/tratar_osm.py`): consulta `amenity=school` nas cinco áreas administrativas (nível 8) com `out center` (escolas mapeadas como área são representadas por um ponto central). 48 lidas, 0 duplicadas, 0 fora do recorte. Atribuição de `cd_setor` e `cod_ibge` por `ST_Within`: todas as 48 caíram em algum setor.
3. **Cursos d'água** (`scripts/tratar_osm.py`): consulta `waterway` = `river` ou `stream`, uma por município. 379 trechos brutos, 8 duplicados removidos (trechos que aparecem em dois municípios), 5 descartados por ficarem fora do recorte, **366 finais**. Os trechos **não foram cortados** pelos limites municipais: mantêm o comprimento completo. Geometrias validadas (`make_valid`) e convertidas para `MultiLineString`.
4. **Reprojeção** de escolas e rios (WGS 84, padrão do OSM) para EPSG:4674.
5. **Carga:** `scripts/gerar_dados_sql.py` gera `sql/dados.sql` a partir dos GeoPackages tratados.
6. **Validação** (`sql/consultas.sql`): 0 geometrias nulas, vazias ou inválidas; 0 escolas fora do setor declarado; 0 divergências de município.

## 2. Descrição das tabelas

### Tabela `municipio` (tabela de domínio)

Municípios do recorte. **Sem geometria** · Registros: 5.

| Coluna | Tipo | Tam. / Domínio | Nulo? | PK / FK | Descrição | Exemplo |
|---|---|---|---|---|---|---|
| `cod_ibge` | integer | 7 dígitos | Não | PK | Código do município no IBGE. | 3136207 |
| `nome` | varchar | 100 · único | Não | | Nome do município. | João Monlevade |
| `uf` | char | 2 · padrão `MG` | Não | | Sigla da unidade da federação. | MG |

### Tabela `dependencia_administrativa` (tabela de domínio)

Classifica a esfera administrativa das escolas. **Sem geometria** · Registros: 3.

| Coluna | Tipo | Tam. / Domínio | Nulo? | PK / FK | Descrição | Exemplo |
|---|---|---|---|---|---|---|
| `codigo` | varchar | 15 · ver seção 4 | Não | PK | Código da dependência. | PUBLICA |
| `descricao` | varchar | 80 | Não | | Descrição do código. | Estabelecimento publico |

### Tabela `setor_censitario`

Setores censitários do Censo 2022 nos cinco municípios. **Geometria:** MultiPolygon · **SRID:** 4674 · **Registros:** 414.

| Coluna | Tipo | Tam. / Domínio | Nulo? | PK / FK | Descrição | Exemplo |
|---|---|---|---|---|---|---|
| `cd_setor` | varchar | 20 · 15 dígitos | Não | PK | Código do setor censitário (IBGE). | 310600205000001 |
| `situacao` | varchar | 30 · `Urbana`, `Rural` | Não | | Situação do setor. | Urbana |
| `cd_sit` | varchar | 10 · ver seção 4 | Sim | | Código da situação detalhada do setor (IBGE). | 1 |
| `cd_tipo` | varchar | 10 · ver seção 4 | Sim | | Código do tipo do setor (IBGE). | 0 |
| `area_km2` | numeric | (14,6) · ≥ 0 | Sim | | Área do setor em km², conforme o IBGE. | 0.209974 |
| `cd_mun` | integer | 7 dígitos | Não | FK | Município do setor. Referencia `municipio.cod_ibge`. | 3106002 |
| `nm_dist` | varchar | 150 | Sim | | Nome do distrito. | Bela Vista de Minas |
| `nm_subdist` | varchar | 150 | Sim | | Nome do subdistrito. **Sempre nulo neste recorte** (0 de 414). | (nulo) |
| `cd_bairro` | varchar | 20 | Sim | | Código do bairro. **Sempre nulo neste recorte** (0 de 414). | (nulo) |
| `nm_bairro` | varchar | 150 | Sim | | Nome do bairro. **Sempre nulo neste recorte** (0 de 414). | (nulo) |
| `geom` | geometry | MultiPolygon, 4674 | Não | | Limite do setor. | (geometria) |

### Tabela `escola`

Escolas mapeadas no OpenStreetMap. **Geometria:** Point · **SRID:** 4674 · **Registros:** 48.

| Coluna | Tipo | Tam. / Domínio | Nulo? | PK / FK | Descrição | Exemplo |
|---|---|---|---|---|---|---|
| `id_escola` | serial | gerado | Não | PK | Identificador interno. | 1 |
| `osm_id` | varchar | 30 · único | Não | | Identificador do objeto no OpenStreetMap (tipo/id). | way/319764400 |
| `nome` | varchar | 200 | Não | | Nome da escola. Valor `(sem nome)` quando o OSM não informa (6 de 48). | Escola Estadual Dr. Geraldo Parreiras |
| `cod_inep` | varchar | 20 | Sim | | Código INEP da escola (tag `ref:INEP`). Preenchido em 31 de 48. | 31103527 |
| `logradouro` | varchar | 200 | Sim | | Logradouro (tag `addr:street`). Preenchido em 34 de 48. | Avenida Aeroporto |
| `bairro` | varchar | 150 | Sim | | Bairro (tag `addr:suburb`). Preenchido em 30 de 48. | Vila Tanque |
| `cod_ibge` | integer | 7 dígitos | Não | FK | Município onde está a escola. Referencia `municipio.cod_ibge`. | 3136207 |
| `cd_setor` | varchar | 20 | Não | FK | Setor que contém a escola (`ST_Within`). Referencia `setor_censitario.cd_setor`. | 313620705000136 |
| `dependencia` | varchar | 15 · ver seção 4 | Não | FK | Esfera administrativa. Referencia `dependencia_administrativa.codigo`. | NAO_INFORMADA |
| `dt_coleta` | date | AAAA-MM-DD | Não | | Data da coleta no OSM. | 2026-11-17 |
| `geom` | geometry | Point, 4674 | Não | | Localização da escola. | POINT(-43.17 -19.81) |

### Tabela `curso_dagua`

Trechos de rios e córregos mapeados no OpenStreetMap. **Geometria:** MultiLineString · **SRID:** 4674 · **Registros:** 366.

| Coluna | Tipo | Tam. / Domínio | Nulo? | PK / FK | Descrição | Exemplo |
|---|---|---|---|---|---|---|
| `id_trecho` | serial | gerado | Não | PK | Identificador interno. | 1 |
| `osm_id` | varchar | 30 · único | Não | | Identificador do objeto no OpenStreetMap (tipo/id). | way/241763781 |
| `nome` | varchar | 150 | Sim | | Nome do curso d'água. Preenchido em 137 de 366. | Rio Piracicaba |
| `tipo` | varchar | 10 · `RIO`, `CORREGO`, `OUTRO` | Não | | Tipo (tag `waterway`: `river` ou `stream`). | RIO |
| `intermitente` | boolean | | Sim | | Curso intermitente (tag `intermittent`). Preenchido em 8 de 366. | (nulo) |
| `extensao_km` | numeric | (10,3) · ≥ 0 | Sim | | Extensão do trecho completo em km, calculada em EPSG:31983. | 87.341 |
| `fonte` | varchar | 10 | Não | | Fonte do dado. | OSM |
| `dt_coleta` | date | AAAA-MM-DD | Não | | Data da coleta no OSM. | 2026-11-17 |
| `geom` | geometry | MultiLineString, 4674 | Não | | Traçado do trecho. | (geometria) |

## 3. Relacionamentos

| Origem | Destino | Tipo | Descrição |
|---|---|---|---|
| `setor_censitario.cd_mun` | `municipio.cod_ibge` | FK 1:N | Cada setor pertence a um município. |
| `escola.cod_ibge` | `municipio.cod_ibge` | FK 1:N | Cada escola pertence a um município. |
| `escola.cd_setor` | `setor_censitario.cd_setor` | FK 1:N | Cada escola está em um setor censitário. |
| `escola.dependencia` | `dependencia_administrativa.codigo` | FK 1:N | Cada escola tem uma dependência. |
| `escola.geom` | `setor_censitario.geom` | Espacial | `ST_Within(escola.geom, setor_censitario.geom)`: valida `cd_setor` (0 divergências). |
| `curso_dagua.geom` | `setor_censitario.geom` | Espacial N:N | `ST_Intersects`: um curso d'água pode atravessar vários setores. |
| `escola.geom` | `curso_dagua.geom` | Espacial | `ST_DWithin(..., 500)` sobre `geography`: escolas a até 500 m de um curso d'água (22 das 48 escolas). |

## 4. Domínios e códigos

| Coluna | Valor | Significado |
|---|---|---|
| `escola.dependencia` | `PUBLICA` | Estabelecimento público (tag `operator:type=public`). 2 escolas. |
| | `PRIVADA` | Estabelecimento privado (tag `operator:type=private`). 0 escolas neste recorte. |
| | `NAO_INFORMADA` | O OSM não informa a dependência. 46 escolas. |
| `curso_dagua.tipo` | `RIO` | `waterway=river`. 16 trechos. |
| | `CORREGO` | `waterway=stream`. 350 trechos. |
| | `OUTRO` | Reservado; 0 trechos. |
| `setor_censitario.situacao` | `Urbana` | 349 setores. |
| | `Rural` | 65 setores. |
| `setor_censitario.cd_sit` | `1` | Cidade ou Vila: área urbana de alta densidade de edificações. 317 setores. |
| | `2` | Cidade ou Vila: área urbana de baixa densidade de edificações. 17 setores. |
| | `3` | Núcleo urbano. 15 setores. |
| | `5` | Aglomerado rural: povoado. 7 setores. |
| | `8` | Área rural (exclusive aglomerados). 58 setores. |
| `setor_censitario.cd_tipo` | `0` | Não especial. 395 setores. |
| | `1` | Aglomerado subnormal (Favela e Comunidade Urbana). 5 setores. |
| | `4` | Setor com baixo patamar domiciliar. 4 setores. |
| | `6` | Unidade prisional. 3 setores. |
| | `7` | Convento / Hospital / ILPI / IACA. 1 setor. |
| | `9` | Agrupamento quilombola. 6 setores. |

Fonte dos códigos de `cd_sit` e `cd_tipo`: IBGE, Quadro Geográfico de Referência, Setor Censitário (Quadro 1, classificação por situação e tipo).

## 5. Qualidade e limitações

- **Dependência administrativa:** 46 das 48 escolas estão como `NAO_INFORMADA`, porque o OSM raramente registra esse atributo. Escolas claramente estaduais ou municipais aparecem sem classificação. A coluna **não serve** para análises por rede de ensino.
- **Cobertura de escolas:** o OSM é colaborativo e não é um cadastro oficial. As 48 escolas não representam o total real (por exemplo, nenhuma escola em Bela Vista de Minas). Sua distribuição: 37 em João Monlevade, 7 em Itabira, 3 em Rio Piracicaba e 1 em São Gonçalo do Rio Abaixo.
- **Atributos nulos nas escolas:** 6 sem nome (14%), 17 sem código INEP, 14 sem logradouro e 18 sem bairro.
- **Hidrografia incompleta:** 229 dos 366 trechos (63%) não têm nome; `intermitente` só está preenchido em 8. A cobertura depende do mapeamento colaborativo.
- **Trechos não recortados:** os cursos d'água mantêm o comprimento completo, mesmo fora dos limites municipais. O rio Piracicaba, por exemplo, aparece com 87,341 km. Somar `extensao_km` por município superestima a extensão local.
- **Colunas sempre nulas:** `nm_subdist`, `cd_bairro` e `nm_bairro` estão vazias em todos os 414 setores. Foram mantidas por fazerem parte da malha original do IBGE.
- **Limites oficiais x OSM:** os limites municipais do OSM podem diferir levemente da malha do IBGE. Cinco trechos de rio caíram fora do recorte e foram descartados.
- **Escolas mapeadas como área:** são representadas pelo ponto central, o que pode deslocar a posição em dezenas de metros.
- **Temporalidade:** retrato de 17/11/2026. O OSM muda continuamente.
