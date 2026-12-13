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
6. Não instalar dependências globalmente. Para completar VIS-07, a retomada PG-09 pode instalar uma versão exata de `opencv-python-headless` no ambiente virtual local, registrada em `requirements-pg09.lock`; instalar somente esse pacote OpenCV (o namespace `cv2` é compartilhado por variantes). O binding headless desativa dependências de GUI que esta comparação não usa. A comparação deve usar a mesma entrada RGB8 e registrar versão/licença/operações/duração; medições de duas capturas pequenas são diagnóstico local, não estimativa geral de throughput.

## Aditivo de execução — 2026-12-12

A autorização do usuário para executar testes e alterar configurações no PC permite reabrir a decisão operacional bloqueada acima, mantendo a regra de nenhuma instalação global. O `.venv` usa Python 3.12.3 e NumPy 2.5.5; `cv2` estava ausente na revalidação. Será usado `opencv-python-headless==5.1.0.95` somente no `.venv`, com pin no lockfile da PG-09. Fonte de distribuição e documentação: https://pypi.org/project/opencv-python-headless/ e https://github.com/opencv/opencv-python (consultadas em 2026-12-12); wrapper MIT, OpenCV Apache-2.0, conforme metadados/licenças do projeto upstream. Nenhum conteúdo de ROM/captura será enviado; somente o pacote público será baixado.

## Consequências

Uma implementação stdlib fica executável sem instalar bibliotecas e audita cada transformação, mas não substitui o baseline OpenCV exigido nem detector treinado. A captura/importação real deve provar origem/run/session; fixtures sintéticas nunca incrementam cobertura de jogo.
