# Roteiro da apresentação - 10 a 15 minutos

## Integrante 1 - modelo e demonstração técnica

### 1. Contexto e problema (1 min 30 s)
- Apresentar a persona: gestor de frota regional.
- Explicar a tensão entre custo de combustível e custo do motorista.

### 2. Dados e modelo (2 min)
- Mostrar o recorte OBD-2 e o ajuste `F(v)`.
- Apresentar `J(v) = α·F(v)·d + β·d/v`.
- Informar os coeficientes, a amostra limpa e o R² por bins.

### 3. Cálculo diferencial (3 min)
- Mostrar `J'(v)`, `J''(v)` e a resolução dos pontos críticos.
- Explicar a análise de fronteira e a escolha do mínimo.
- Apresentar sensibilidade a ±20% de α e β.

### 4. API e demonstração (2 min)
- Executar uma simulação na interface.
- Mostrar o cartão “Como a solução foi escolhida”.
- Demonstrar o histórico e uma exportação ou importação.

## Integrante 2 - arquitetura e produto

### 5. Arquitetura e persistência (2 min)
- Explicar React/Vite/Tailwind/Recharts → FastAPI → SymPy → SQLite.
- Mostrar o contrato JSON e os endpoints.
- Destacar validação Pydantic, logs e tratamento de erros.

### 6. Front-end e experiência (1 min 30 s)
- Mostrar formulário, gráfico, métricas e histórico.
- Explicar como os dados atendem à persona.

### 7. Validação e resultados (1 min 30 s)
- Citar os oito testes automatizados.
- Explicar mínimo interior, fronteiras, import/export e persistência.

### 8. Limites e encerramento (1 min)
- Reconhecer que o modelo é simplificado e não considera tráfego ou clima.
- Citar trabalho futuro: dados por horário e tipo de veículo.
- Encerrar com o resumo das entregas.

## Perguntas possíveis

- Por que usar OBD-2? Resposta: base real reduz o uso de coeficientes arbitrários.
- Como SymPy participa do cálculo? Resposta: monta expressões, deriva e resolve os pontos críticos.
- Por que pode haver mínimo na fronteira? Resposta: o domínio é limitado e o ponto crítico pode ficar fora dele.
- Como o sistema lida com importação inválida? Resposta: valida cada linha e devolve contagens e erros.
