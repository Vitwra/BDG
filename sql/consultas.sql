-- ===== 1. Tipos geometricos e SRID declarados =====
SELECT f_table_name AS tabela, type AS tipo_geometria, srid
FROM geometry_columns
WHERE f_table_schema = 'public'
ORDER BY f_table_name;

-- ===== 2. Validade das geometrias (esperado: 0 em tudo) =====
SELECT 'setor_censitario' AS tabela,
       count(*) FILTER (WHERE geom IS NULL OR ST_IsEmpty(geom) OR NOT ST_IsValid(geom)) AS problemas
FROM setor_censitario
UNION ALL
SELECT 'escola', count(*) FILTER (WHERE geom IS NULL OR ST_IsEmpty(geom) OR NOT ST_IsValid(geom)) FROM escola
UNION ALL
SELECT 'curso_dagua', count(*) FILTER (WHERE geom IS NULL OR ST_IsEmpty(geom) OR NOT ST_IsValid(geom)) FROM curso_dagua;

-- ===== 3. Coerencia espacial das chaves (esperado: 0) =====
-- escola fora do setor declarado
SELECT count(*) AS escolas_fora_do_setor
FROM escola e JOIN setor_censitario s ON s.cd_setor = e.cd_setor
WHERE NOT ST_Within(e.geom, s.geom);

-- municipio da escola diferente do municipio do setor
SELECT count(*) AS escolas_municipio_divergente
FROM escola e JOIN setor_censitario s ON s.cd_setor = e.cd_setor
WHERE e.cod_ibge <> s.cd_mun;

-- ===== 4. Registros por tabela e municipio =====
SELECT m.nome, count(DISTINCT s.cd_setor) AS setores, count(DISTINCT e.id_escola) AS escolas
FROM municipio m
LEFT JOIN setor_censitario s ON s.cd_mun = m.cod_ibge
LEFT JOIN escola e ON e.cod_ibge = m.cod_ibge
GROUP BY m.nome ORDER BY m.nome;

-- ===== 5. Preenchimento das colunas (nao nulos) para o dicionario =====
SELECT 'setor_censitario' AS tabela, count(*) AS total, count(cd_sit) AS cd_sit, count(cd_tipo) AS cd_tipo,
       count(area_km2) AS area_km2, count(nm_dist) AS nm_dist, count(nm_subdist) AS nm_subdist,
       count(cd_bairro) AS cd_bairro, count(nm_bairro) AS nm_bairro
FROM setor_censitario;

SELECT 'escola' AS tabela, count(*) AS total, count(cod_inep) AS cod_inep,
       count(logradouro) AS logradouro, count(bairro) AS bairro,
       count(*) FILTER (WHERE nome = '(sem nome)') AS sem_nome
FROM escola;

SELECT 'curso_dagua' AS tabela, count(*) AS total, count(nome) AS nome,
       count(intermitente) AS intermitente, count(extensao_km) AS extensao_km
FROM curso_dagua;

-- ===== 6. Dominios =====
SELECT situacao, count(*) FROM setor_censitario GROUP BY 1 ORDER BY 1;
SELECT cd_tipo, count(*) FROM setor_censitario GROUP BY 1 ORDER BY 1;
SELECT dependencia, count(*) FROM escola GROUP BY 1 ORDER BY 1;
SELECT tipo, count(*) FROM curso_dagua GROUP BY 1 ORDER BY 1;

-- ===== 7. Uma linha de exemplo por tabela (sem geometria) =====
SELECT cd_setor, situacao, cd_sit, cd_tipo, area_km2, cd_mun, nm_dist, nm_subdist, cd_bairro, nm_bairro
FROM setor_censitario ORDER BY cd_setor LIMIT 1;

SELECT id_escola, osm_id, nome, cod_inep, logradouro, bairro, cod_ibge, cd_setor, dependencia, dt_coleta
FROM escola WHERE nome <> '(sem nome)' ORDER BY id_escola LIMIT 1;

SELECT id_trecho, osm_id, nome, tipo, intermitente, extensao_km, fonte, dt_coleta
FROM curso_dagua WHERE nome IS NOT NULL ORDER BY id_trecho LIMIT 1;

-- ===== 8. Consulta espacial de exemplo: escolas a ate 500 m de um curso d'agua =====
SELECT e.nome, m.nome AS municipio,
       round(min(ST_Distance(e.geom::geography, c.geom::geography))::numeric) AS dist_m
FROM escola e
JOIN municipio m ON m.cod_ibge = e.cod_ibge
JOIN curso_dagua c ON ST_DWithin(e.geom::geography, c.geom::geography, 500)
GROUP BY e.id_escola, e.nome, m.nome
ORDER BY dist_m;