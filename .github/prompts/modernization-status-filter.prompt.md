---
description: 'Adicionar filtro de status acessível ao Modernization Lab, com contexto, guardrails e critérios de aceitação.'
---

# Evolução assistida — filtro de status

## 1. Papel e objetivo
Atue como engenheiro de software responsável pela manutenção deste laboratório independente. Como usuário de negócio, preciso filtrar as solicitações por status na tela “Acompanhar execução”, sem perder as ações já disponíveis.

## 2. Contexto obrigatório
Antes de editar, leia:
- .github/instructions/modernization-lab.instructions.md
- modernization-lab/README.md
- modernization-lab/docs/architecture.md
- modernization-lab/frontend/App.jsx
- modernization-lab/frontend/client.cjs
- modernization-lab/frontend/client.test.cjs
- modernization-lab/package.json

Use o framework existente como fonte de verdade. O frontend React consome GET /api/requests; o backend Python + SQLite mantém o estado das solicitações. A aplicação usa somente dados fictícios.

## 3. Requisitos funcionais
- Na seção “Acompanhar execução”, adicione um seletor acessível chamado “Filtrar por status”.
- Opções: Todos (padrão), Pendente (pending), Em nova tentativa (retry), Concluído (succeeded), Falha definitiva (dead).
- Filtre localmente a lista já carregada, sem novas chamadas à API.
- Mostre “Nenhuma solicitação com este status.” quando não houver resultados.
- Preserve o filtro ao atualizar a lista ou executar uma etapa do worker.
- Mantenha as ações de editar e excluir disponíveis somente para pending com attempts igual a zero.

## 4. Restrições e guardrails
Reutilize componentes, estilo e convenções existentes. Limite a mudança ao frontend e aos testes necessários. Não altere API, schema SQLite, contratos, idempotência, política de retry, permissões, credenciais ou dependências sem aprovação. Não execute comandos em nuvem, não envie notificações, não faça commit ou deploy. Se houver conflito entre requisitos e arquitetura, explique e peça decisão antes de alterar o contrato.

## 5. Critérios de aceitação
- Todos exibe todos os registros recebidos da API, na ordem existente.
- Cada opção exibe exclusivamente registros com o status correspondente.
- A lista vazia mostra a mensagem definida, sem inventar registros.
- Atualizações da lista não redefinem o filtro; a interface continua operável por teclado.
- As regras de edição/exclusão e os testes de idempotência e conflito permanecem válidos.
- Adicione testes automatizados para todos, cada status e resultado vazio; use o runner existente. Se necessário, extraia a função de filtragem para um módulo puro e inclua os novos testes no script npm test, sem instalar dependências.

## 6. Execução e validação
Primeiro apresente um plano curto e os arquivos previstos. Depois aplique a menor alteração necessária, inspecione o diff e execute, na pasta modernization-lab:
  npm test
  npm run build
  python -m unittest discover -s tests -v
Se faltarem dependências, informe o bloqueio; não instale pacotes nem execute comandos externos sem autorização. Faça também uma revisão manual dos estados e da acessibilidade, se o ambiente permitir.

## 7. Entrega esperada
Responda com resumo da mudança, arquivos alterados, critérios atendidos, resultados reais dos testes, eventuais limitações e roteiro simples para validação pelo usuário. Não declare sucesso em testes não executados. Aguarde revisão humana antes de qualquer publicação.
