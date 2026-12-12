# Referências técnicas iniciais e validação

Referências consultadas para orientar os prompts; não garantem compatibilidade no ambiente local. O Codex deve verificar documentação da versão instalada, licença, commit e comandos reais em cada fase. Não fornecer estas referências ao agente cego.

- mGBA scripting API: https://mgba.io/docs/scripting.html — APIs de scripting e stepping; validar versão e backend.
- mGBA repositório: https://github.com/mgba-emu/mgba — emulador, builds e licença.
- Libretro mGBA core: https://docs.libretro.com/library/mgba/ — alternativa de integração a avaliar no spike.
- pret/pokefirered: https://github.com/pret/pokefirered — referência de descompilação FireRed/LeafGreen em inglês e hashes das revisões; verificar compatibilidade e licença, não redistribuir ROM ou assets.
- Gymnasium: https://gymnasium.farama.org/ — contratos de ambientes e validação.
- Stable-Baselines3: https://stable-baselines3.readthedocs.io/ — algoritmos e documentação da versão instalada.
- PyTorch: https://pytorch.org/docs/stable/ — treino local e reprodutibilidade.
- OpenCV: https://docs.opencv.org/ — processamento visual.
- Tauri: https://v2.tauri.app/ — desktop/IPC.
- Angular: https://angular.dev/ — arquitetura e versão disponível.
- PokéAgent Challenge: https://pokeagentchallenge.com/ — referência de benchmark de agentes e planejamento de longo horizonte.
- AI Plays Pokémon: https://github.com/andreasvig/ai-plays-pokemon — referência de agente visual FireRed; analisar limitações e acesso a mapas antes de comparar.

O diferencial pretendido é a combinação testável de descoberta de regras, experimentos contrafactuais, revisão de crenças e adaptação em variantes desconhecidas, não uma alegação de prioridade mundial. Fazer revisão bibliográfica versionada na fase de benchmark.
