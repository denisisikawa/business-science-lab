# Validação

## Testes locais

Comandos reproduzíveis, executados em Python 3.11 e Node.js 22:

```sh
python -m unittest discover -s modernization-lab/tests -v
cd modernization-lab
npm test
npm run build
```

Os 11 testes Python cobrem CRUD e trilha, edição desatualizada, exclusão lógica, deduplicação sob submissões concorrentes, dois workers, retry com prazo, sucesso sem reexecução, dead após três falhas, reabertura do SQLite, contrato inválido, HTTP 202/Location/Retry-After, conflito, tipo/tamanho de corpo e origem, exportação, paginação Graph, minimização, 429, 403 e rejeição de entrada não sintética/URL externa. Os dois testes JavaScript verificam o transporte da chave/payload e propagação de conflito HTTP. O build compila e empacota React.

O workflow `modernization-lab.yml` repete os testes e build sem credenciais de nuvem. O estado remoto do CI deve ser consultado no PR; sucesso local não é declaração de sucesso remoto.

## Verificação do portfólio

`python scripts/check_portfolio_site.py` verifica estrutura, traduções, arquivos e navegação da página principal. O número esperado de cards foi atualizado para nove. A nova página pública apresenta o caso e o caminho de reprodução; a aplicação React depende do servidor local e não funciona como backend no GitHub Pages.

## Limitações da verificação

Sem execução de `.sppkg`, fluxo Power Automate, token/endpoint Graph real, notebook Spark/Databricks ou comandos autenticados da CLI. Testes Graph usam transporte simulado. Não foi feita auditoria completa de acessibilidade, teste de carga ou revisão de segurança de produção. Não há medição de ganho operacional ou de IA. A existência de fontes oficiais não valida automaticamente a composição proposta.

## Ampliação da arquitetura de referência

O blueprint, o plano por fases, a análise crítica das fontes e os exemplos JSON descrevem trabalho proposto; não acrescentam recursos cloud à implementação local. As referências novas foram consultadas em 01/12/2026, incluindo o conteúdo público dos artigos e a documentação oficial de suporte/autorização.

Na ampliação, os 11 testes Python existentes passaram novamente. Foram verificados os anchors únicos da página do caso, os recursos locais, a leitura do JSON de interfaces futuras, a estrutura/traduções da página principal e a sintaxe do seu JavaScript. A nova página foi revisada no navegador em desktop e em viewport móvel de 390 × 844; o grid passou para uma coluna e não houve overflow horizontal do documento nessa verificação. Isso não equivale a auditoria completa de acessibilidade ou a teste em todos os dispositivos.
