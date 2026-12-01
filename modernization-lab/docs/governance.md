# Governança e limites

## Procedência e colaboração

Projeto educacional independente baseado apenas nas fontes públicas listadas. Não importar código, prompts, dados, configurações, diagramas ou decisões de sistemas privados. Não atribuir implantação, resultado financeiro ou ganho de produtividade a este laboratório. A composição proposta não reivindica originalidade ou exclusividade.

Agradecimentos nominais só devem ser incluídos após confirmar o fato específico e obter consentimento da pessoa para o texto e o canal. Se alguém trouxe uma ideia, isso não comprova indicação de uma publicação. A versão atual não contém atribuição pessoal. Referências comunitárias são creditadas por seus links; nenhum código PnP foi copiado. Antes de reutilizar código de terceiros, verificar sua licença e preservar os avisos aplicáveis. O repositório não possuía licença global na inspeção; esta entrega não escolhe uma licença pelo mantenedor.

## Controles implementados

- Dados de serviço constantes e fictícios; tipos de operação permitidos por lista fechada.
- Validação de entrada, limite de corpo, SQL parametrizado, chave única e edição otimista.
- Exclusão lógica preserva a chave e trilha; não equivale a apagar dados pessoais.
- API vinculada a 127.0.0.1, valida Host/Origin, sem CORS aberto, conteúdo JSON nas mutações.
- React escapa conteúdo de texto; sem HTML arbitrário. CSP local restringe recursos à mesma origem.
- Exportação omite títulos/identificadores; não há payload em logs HTTP.
- Graph sem rede automática; paginação validada e erro sem vazar corpo remoto.

## Limites e ameaças residuais

| Risco / necessidade | Limite atual e decisão antes de produção |
| :-- | :-- |
| Identidade e autorização | Ausentes na demo. Integrar identidade, validação de audiência/escopo e autorização por recurso no backend |
| Cliente local malicioso | Loopback não autentica. Qualquer processo local pode chamar API; usar somente dados sintéticos |
| Disponibilidade e escala | SQLite e HTTPServer simples; worker manual. Sem SLA, benchmark ou evidência de escala |
| Efeitos externos duplicados | Nenhum efeito real é executado. Implementar ledger/outbox, deduplicação e reconciliação no adaptador real |
| Retry e recuperação | Backoff local de três tentativas. Sem jitter, lease, circuito, replay de dead ou DLQ de broker |
| Retenção | jobs/events permanecem no arquivo local. Definir retenção, acesso, descarte e requisitos legais antes de dados reais |
| Observabilidade | Eventos locais básicos; faltam métricas operacionais, alertas e rastreamento distribuído |
| UI e acessibilidade | Labels, estado anunciado, foco e layout responsivo; sem auditoria completa ou automação de navegador nesta entrega |
| Serviços Microsoft/Databricks | Precisam de ambiente autorizado, licenças, DLP, consentimento, configuração e testes próprios |
| Segurança de software | Lockfile, CI sem secrets; ainda requer análise de dependências, revisão humana e política de atualização |

Responsabilidades sugeridas: mantenedor de aplicação cuida de contrato/UI e testes; responsável de plataforma cuida de identidade, conectores e custos; responsável de dados aprova schema, procedência e retenção; revisor humano aprova alterações e conteúdo público.

## Engenharia assistida por IA

As instruções em `.github/instructions/modernization-lab.instructions.md` foram criadas para este código público. Não garantem obediência ou segurança. Mudanças propostas por IA passam por diff, testes e revisão humana, com fontes e limitações. Não há prompt privado, métricas de aceleração ou alegação de que Copilot executou este projeto.
