# Catálogo de campos privilegiados — PG-08

Este catálogo descreve disponibilidade de evidência, não valores observados. Campos privilegiados nunca entram no canal do agente em `VISION_ONLY`. Nenhum campo possui offsets de produção nesta revisão do projeto.

| Campo | Categoria | Status | Source of truth exigida | Evidência disponível | Provenance |
|---|---|---|---|---|---|
| Map ID | mapa | unsupported | símbolos/endereço da revisão exata + comparação com mapa visível | nenhuma validação de endereço para ROM identificada | privileged |
| Coordenadas X/Y | posição | unsupported | símbolos/endereço da revisão exata + alinhamento com movimento visível | nenhuma | privileged |
| Estado de batalha | batalha | unsupported | estado estruturado da revisão + transições visuais sincronizadas | nenhuma | privileged |
| Party, espécie, nível e HP | party | unsupported | estrutura da revisão + tela de party/OCR independente | nenhuma | privileged |
| Inventário e quantidades | inventário | unsupported | estrutura da revisão + tela de bag independente | nenhuma | privileged |
| Flags, badges e eventos | progressão | unsupported | símbolos/flags da revisão + eventos observáveis | nenhuma | privileged |
| Contador de passos | movimento | unsupported | contador da revisão + amostra controlada de deslocamento | nenhuma | privileged |

Não há perfil de ROM de produção em `configs/oracle-profiles/index.json`. O único perfil ROM conhecido nos arquivos públicos de identidade do projeto está `unknown/unmatched`; header `BPRE` não basta. Para habilitar um campo, deve haver fonte por endereço/revisão, prova do SHA-256 local, bounds e endianness, leitor read-only, evidência temporal contra captura/OCR/evento humano em pelo menos uma sessão controlada, repetição e análise de divergência. Perfis e capturas privados, quando existirem, ficam em `.local/oracle` e não no Git.

Fixtures em `tests/test_oracle_adapter.py` são rotuladas como sintéticas. Elas validam apenas limites do software e não mudam `unsupported` para `verified` neste inventário.
