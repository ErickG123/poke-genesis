# ADR-0006 — Curadoria e armazenamento do atlas de referência

- **Status:** Aceita e validada em PG-07.
- **Data:** 2026-12-12
- **Contexto:** PG-07 precisa de fonte rastreável e pesquisável sem contaminar atlas observado ou canal do agente. O registro local da ROM está unknown/unmatched. `pret/pokefirered` é uma fonte pública útil, mas metadados do repositório reportam `license: null`.

## Decisão

1. Fixar fontes por URL, commit, path e linhas; registrar separadamente fatos extraídos da referência, observações reais e compatibilidade da ROM. Um fato source-verified não equivale a confirmado na ROM local.
2. Não clonar a fonte, importar código/assets/texto em massa nem assumir licença. Versionar somente identificadores/relacionamentos factuais mínimos necessários à cobertura inicial, com atribuição ao source e `license_status=not_declared`.
3. Manter registros no EventStore privado do namespace `reference_atlas`, em `.local/atlas/reference`, usando papel researcher; o router não concede leitura desse namespace ao papel agent.
4. Busca e cobertura usam API de leitura limitada e não expõem handle/path do store ao agente. Denominador não documentado permanece unknown e não gera percentuais.
5. Cada perfil de fonte tem variante própria. Não fazer join automático com ROM local, atlas observado, dados de avaliação ou agente.

## Alternativas

- Importar toda a descompilação: rejeitada por licença não declarada e por risco de copiar conteúdo protegido.
- Colocar a referência em `observed_atlas` ou `agent_knowledge`: rejeitada por mistura epistemológica e contaminação do agente cego.
- Usar conhecimento não atribuído ou fazer match por nome/header: rejeitada, pois a identidade da ROM local permanece não resolvida.

## Consequências

O catálogo inicial é deliberadamente pequeno, porém auditável e expansível. Antes de ampliar dados derivados dessa fonte, é necessário confirmar permissão/licença ou escolher referências com termos explícitos. A storage ACL é uma boundary de aplicação documentada em ADR-0005, não uma sandbox de SO.

## Fontes verificadas

- `https://github.com/pret/pokefirered`, commit `ce6406d8c2eaf46d543c8a2606de0c3cb1951982`, metadata consultada em 2026-12-12. A API de repositórios devolve `license: null`; não permite concluir uma licença concedida.
- `data/maps/PalletTown/map.json`, mesmo commit, linhas 509–560: ID, tipo e conexão para Route 1.
- `data/maps/Route1/map.json`, mesmo commit, linhas 312–363: ID, tipo e conexões com Pallet Town/Viridian City.
- `data/maps/ViridianCity/map.json`, mesmo commit, linhas 734–794: ID, tipo e conexões adjacentes.
- README upstream: identifica o projeto como descompilação inglesa FireRed/LeafGreen e lista hashes de builds; isso não identifica a ROM do usuário.
