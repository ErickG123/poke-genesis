# Auditoria UX PG-29 — Document Explorer

## Escopo e método

Revisão estática dos componentes Angular e execução E2E local em Chromium com viewport padrão e 390×844. Não foi usado leitor de tela nem ferramenta automática de contraste/axe; os achados abaixo não equivalem a certificação de acessibilidade.

## Evidências e resultados

| Item | Verificação | Resultado |
|---|---|---|
| Navegação sem mouse | Links e botões semânticos; foco visível de 3 px; atalhos existentes permanecem mapeados | PASS em revisão e E2E do atalho `Ctrl+Shift+2` |
| Busca e filtros | Labels associados a `input[type=search]` e `select`; estado de resultados em `aria-live` | PASS em Vitest/E2E |
| Seleção de documento | Lista usa `button`, seleção declarada com `aria-current`; detalhe tem `aria-live` | PASS em revisão e E2E |
| Carregando/erro/vazio | Mensagem `role=status`, `role=alert` e resultado vazio; retry local | PASS em testes de componente para catálogo inválido; vazio coberto pela lógica |
| Origem e status | Nome de namespace, path e hash SHA-256 visíveis; status ausente aparece como desconhecido | PASS em teste local |
| Atlas | Grupos separados para `reference_atlas` e `observed_atlas`; banner explica limites | PASS em E2E |
| Redução de movimento | Regra `prefers-reduced-motion`; nenhuma animação essencial | PASS em inspeção de CSS |
| Responsividade | Filtros flexíveis, índice em coluna abaixo de 760 px, viewport 390×844 sem scroll horizontal da página | PASS em E2E após corrigir overflow da barra de navegação |
| Contraste | Usa tokens de cor da aplicação; sem medição de contraste numérica nesta fase | PARCIAL |
| Conteúdo extenso | Busca percorre strings carregadas; lista pagina em blocos de 10; documento é mostrado em `<pre>` com wrap/scroll | PARCIAL; sem benchmark de catálogo de grande escala |

## Limitações de UX

- Markdown é mostrado como texto de fonte escapado pelo Angular. Referências internas allowlisted são botões navegáveis; links externos continuam texto e não abrem rede.
- A página de Atlas não desenha geometria porque o projeto não tem mapa observado real com dimensões/camadas aprovadas.
- A UI documental não consulta SQLite, runs privados, frames, saves, datasets ou oracle. Ela navega as fontes allowlisted incluídas no bundle.
- Configurações ainda cobrem idioma/tema; caminho de armazenamento, retenção, backup/restauração e export de conteúdo completo não estão implementados.
