# Feature: Normalizacao de placa para decodificacao

## Objetivo
Garantir que o fluxo de decodificacao de placa aceite entradas com pontuacao e separadores variados, sem falhar por formato.

## Regra de negocio
Antes de consultar o servico externo de decodificacao (COX), a placa deve ser:
- transformada em maiusculo;
- normalizada removendo qualquer caractere nao alfanumerico.

## Criterios de aceite (Gherkin)
```gherkin
Feature: Normalizacao de placa para decodificacao
  Como sistema de propostas
  Quero normalizar a placa antes da consulta COX
  Para reduzir falhas por variacoes de formato digitadas pelo usuario

  Scenario: Placa com pontuacao e separadores variados
    Given uma placa informada como " a.b/c_1234 "
    When o caso de uso ConsultarDecodificacao for executado
    Then a consulta ao COX deve ocorrer com "ABC1234"
    And o retorno deve ser processado normalmente

  Scenario: Placa em branco
    Given uma placa em branco
    When o caso de uso ConsultarDecodificacao for executado
    Then deve ser retornada falha de regra de negocio com mensagem amigavel
```

## Mapeamento de testes
- `ConsultarDecodificacaoTest.deveNormalizarPlacaRemovendoCaracteresNaoAlfanumericos`
- `ConsultarDecodificacaoTest.deveLancarExcecaoQuandoPlacaInvalida`

