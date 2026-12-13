# Dataset card PG-10 — texto e classes de tela

- **Versão:** 0 para rótulos/avaliação PG-10; duas capturas reais title-screen foram emprestadas do dataset PG-09 para smoke OCR, sem rótulos.
- **Frames FireRed:** 2 PNGs 240×160 RGB8 processados; mesmos run/session/variant e split `train`, não são amostra independente.
- **Rótulos humanos FireRed:** 0.
- **Idioma/variante anotados:** nenhum.
- **Split train/calibration/validation/test real:** ambos os frames no train via registry PG-09; nenhum split de avaliação independente; denominadores `unknown`.
- **Acesso/licença:** screenshots, se introduzidas, permanecem privadas; status de licença deve ser declarado antes de qualquer uso/export.
- **Artefato de validação existente:** um raster sintético `POKEMON BAG`, armazenado sob `.local/runs/run-pg10-validation-20261212/`. Não é dataset de jogo, não conta para cobertura e não deve ser usado para calibrar classificadores FireRed.
- **Proveniência de rótulos de smoke:** texto de teste gerado pelo script de validação desta fase; `annotations_source=synthetic_fixture`.
- **Usos proibidos:** apresentar fixture como screenshot ou score de FireRed; calibrar threshold de estado de tela nesse único exemplo; misturar rótulos de avaliação com treino.

- **Run OCR real:** `run-pg10-real-20261212`, saída privada em `.local/runs/run-pg10-real-20261212/`; Tesseract local `eng`, PSM 6, upscale 3. Os outputs diferiram e não foram comparados com transcrição humana; não produziram métricas de acurácia.
- **Estudo de configuração:** `run-pg10-ocr-config-study-retry1-20261213`, oito outputs nos mesmos dois frames `train`, quatro configurações por frame. Cada frame teve quatro hipóteses distintas; isso mede desacordo entre configurações, não acurácia. Nenhum frame/label novo foi adicionado ao dataset.
- **Capturas de diagnóstico posteriores:** boot/logo/animação de introdução e demonstração foram preservados nos runs privados PG-10; não foram importadas ao dataset nem anotadas. Hashes e interpretação estão em `.local/runs/run-pg10-navigation-20261212/navigation-evidence.json`.

Não foi criado corpus público, export COCO/YOLO ou modelo treinado.
