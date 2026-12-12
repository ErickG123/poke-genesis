# ADR-0009 — OCR local e classificação fail-closed de telas

- **Status:** Aceita para implementação PG-10.
- **Data:** 2026-12-12.

## Contexto

PG-09 possui pipeline RGB8/PNG local, mas não OCR nem classes de interface. O host já tem Tesseract CLI 5.5.3 e modelos locais eng/jpn/jpn_vert/osd/por; não há `pytesseract` ou OpenCV no ambiente Python. Saída oficial TSV registra retângulo e confiança no nível de palavra. Não há frames FireRed ou anotações humanas para calibrar template/cor/OCR.

## Decisão

1. Invocar exclusivamente CLI Tesseract instalada localmente, por subprocesso com input PNG por stdin, idiomas e page segmentation mode explicitamente permitidos, timeout e saída tabular TSV. Não invocar shell e não baixar modelos.
2. Preservar texto bruto, produzir normalização Unicode NFC separada, conservar caixas de palavra em coordenadas do frame original e deixar confiança por caractere `null` enquanto engine/API não a fornecer.
3. Classificar tela apenas com perfis de template locais revisados e threshold marcado como calibrado; score de cor/template é heurístico. Perfil ausente, sem calibração, low-confidence e empate => `unknown`.
4. Eventos seguem EventEnvelope PG-04 e provenance do frame. Evento de cursor exige duas observações de cursor com fonte e evidência; OCR de opções sozinho não determina seleção.
5. Separar review humana append-only dos outputs do OCR. Métricas só são válidas com referências anotadas independentemente; fixtures sintéticas testam software apenas.

## Consequências e rollback

Sem amostras reais a implementação será validável como infraestrutura/API, mas GAME-01 permanece BLOCKED. Nenhum modelo é treinado nesta fase. Rollback remove apenas os módulos PG-10/docs versionados; `.local` e imagens do usuário permanecem intactos.
