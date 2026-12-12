# Protocolo de integração com emulador

- A seleção do emulador e da API exige spike documentado, versão/commit/licença e validação do backend real.
- Não acesse estado privilegiado no canal do agente VISION_ONLY. Pixels e ações devem ter provenance e captura/drops explícitos.
- Preserve a ROM original. Nunca use arquivos de save/state do usuário sem registro e cópia privada autorizada.
- Meça custos e limite frames, steps, branches, tempo e disco. Cancelamento deve flushar logs.
- Não afirme stepping/headless/compatibilidade sem execução na versão local escolhida.
