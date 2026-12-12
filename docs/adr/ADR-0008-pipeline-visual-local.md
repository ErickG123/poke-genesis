# ADR-0008 — Pipeline visual local, RGB8 e provenance explícita

- **Status:** Aceita para implementação/validação em PG-09.
- **Data:** 2026-12-12.
- **Contexto:** o emulador fornece RGB8 nativo 240×160; PNG decoder existe mas encoder/debugger e dataset registry ainda não existem. Imagens de jogo não podem ir ao Git nem a serviço externo. `cv2` e `jsonschema` não estão disponíveis no Python local.

## Decisão

1. Implementar encode/decode RGB8, nearest-neighbor inteiro, crop, máscara, diferença e dHash64 em Python stdlib; nenhum resize com interpolação é usado em pixel art.
2. Manter raw RGB8 e PNG lossless privados, content-addressed por SHA-256; deduplicação exata sempre registrada e candidata perceptual usa dHash64/threshold de Hamming explícito, sem exclusão.
3. Dataset exige provenance, anotador, confiança, revisão e evidência; oracle label exige ClosedEpisode e referência de captura. Desconhecido é classe literal `unknown`.
4. Split é estável por hash sobre grupos opacos session/checkpoint/variant; grupo conectado a splits conflitantes bloqueia cadastro. Exports COCO/YOLO só são feitos em novo diretório dentro do dataset local.
5. Preferir APIs e CLI locais até existir UI de anotação; nenhuma imagem, screenshot, label ou dataset será versionado. Nenhum treinamento faz parte desta fase.
6. Não adicionar dependência global nem instalar OpenCV. Sem `cv2`, a comparação OpenCV e throughput de captura real permanecem bloqueados; microbenchmark sintético do baseline próprio é apenas um diagnóstico local.

## Consequências

Uma implementação stdlib fica executável sem instalar bibliotecas e audita cada transformação, mas não substitui o baseline OpenCV exigido nem detector treinado. A captura/importação real deve provar origem/run/session; fixtures sintéticas nunca incrementam cobertura de jogo.
