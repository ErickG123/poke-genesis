# Inventário de cobertura do Pokémon FireRed

Backlog de investigação e catálogo. Não é uma base de respostas fornecida à IA. O conteúdo técnico abaixo é para o desenvolvedor/avaliador; não inserir este arquivo em prompts, memória ou ferramentas do agente cego. Verificar nomes, disponibilidade e diferenças da revisão/idioma real. As categorias são alvos, não afirmação de que foram mapeadas. Não copiar textos/arte do jogo integralmente para distribuição.

## Regras de cobertura
Cada unidade tem namespace (reference/observed), rom_id, variant_id, category, entity_id, status, source/evidence, revision, confidence, notes. Status NOT_MAPPED, PARTIAL, VERIFIED, CONFLICT, NOT_APPLICABLE. Denominador somente quando confirmado por referência compatível; caso contrário mostrar contagem e denominador unknown. Referência verificada não significa que o agente a descobriu. Registrar itens inacessíveis, condicionais, não observáveis ou não implementados. Mapear por área, categoria e campanha, incluindo exceções e revisão. Nunca preencher lacuna com suposição.

| Eixo | Unidades e atributos a mapear |
|---|---|
| Identidade do jogo | header, região/idioma/revisão, checksum, save format, compatibilidade do core, variantes e diferenças |
| Controles | direcional, A/B, L/R, Start/Select, combinações, hold, repetição, menus, opções, contexto, latência |
| Telas e UI | boot/título, continue/new game, opções, menus, submenus, caixas de diálogo, cursor, transições, animações, indicadores, layout, fontes e glifos |
| Mundo e mapas | Kanto, cidades, rotas, edifícios, interiores, caves, dungeons, ilhas Sevii e pós-game acessível, salas, submapas e dimensões verificáveis |
| Geometria | tiles/metatiles, coordenadas de referência, ocupação, câmera, scroll, colisões, elevação, bordas, obstáculos móveis, limites e passagens |
| Conexões | arestas, portas, escadas, warps, entradas/saídas, conexões unidirecionais, destinos, condições e bloqueios |
| Terrenos | superfícies, grama, água, pisos, areia, cavernas, ledges, gelo ou outras superfícies realmente existentes, comportamentos e exceções |
| Navegação | caminhada, corrida, bicicleta, surf, movimentos especiais, obstáculos de campo, restrições, efeitos de progressão |
| NPCs | identidade visual, posição, comportamento, deslocamento, orientação, interação, condições, respostas e eventos; evitar copiar diálogos em massa |
| História e quests | sequência de eventos, prerequisitos, flags de referência, estados observáveis, objetivos, bloqueios, recompensas, caminhos opcionais |
| Treinadores | localização, classe/nome, condições de batalha, equipes e estratégias quando verificáveis, rematches e eventos |
| Ginásios e Liga | áreas, puzzles, líderes, condições, insígnias, Elite Four, campeão, progressão e pós-game |
| Encontros | local, terreno, método, condições, espécies, níveis, distribuição de referência vs amostras observadas, encontros fixos e raros |
| Espécies | identificador de referência, nome visual, sprites/variações locais, tipos, atributos, habilidade, evolução, disponibilidade e exclusividades |
| Formas e variações | sexo quando visível, shiny, formas aplicáveis, diferenças visuais, eventos e status de confirmação |
| Equipe e PC | slots, HP, status, level, experiência, summary, stats, moves, troca, storage, captura e gestão |
| Golpes | nome, tipo, poder, precisão, PP, prioridade, efeitos, alvo, mensagens, animações, aquisição e condições; valores exatos só referência validada |
| Tipos e efetividade | relações de tipos da geração, imunidades, resistências, multiplicadores, STAB, efeitos e exceções; tabela observada inferida separadamente |
| Batalhas | estados, turnos, escolha de ação, dano, crítica, miss, status, boosts, efeitos, itens, fuga, experiência, vitória, derrota e condições especiais |
| Capturas | métodos, Poké Balls, HP/status, efeitos, mensagens, probabilidade de referência, estimativas empíricas e incerteza |
| Progressão de Pokémon | experiência, level, evolução, amizade e condições aplicáveis, aquisição/remoção de golpes, treinamento e efeitos ocultos de referência |
| Inventário | bolsos, itens de cura, balls, key items, TMs/HMs, berries, itens equipados, efeitos, aquisição, restrições, limites |
| Economia | lojas, moedas, preços, vendas, recompensas, serviços, disponibilidade e alterações condicionais |
| Serviços | Centros Pokémon, PC, lojas, transportes e outros serviços presentes, condições e efeitos |
| Pokédex e coleção | regional/nacional, seen/caught, requisitos, dados visíveis, progresso e diferenças da enciclopédia autônoma |
| Sistemas especiais | Safari Zone, Game Corner, pesca, troca/link quando disponível, eventos opcionais, mecânicas de pós-game; marcar não suportado por emulador |
| Tempo e aleatoriedade | RNG, timing, RTC quando aplicável, eventos estocásticos, saves, reset e efeito em experimentos; avaliação privilegiada separada |
| Áudio e feedback | sinais sonoros, música por contexto, efeitos e transições; áudio é modalidade separada, não parte de Vision Only sem modo declarado |
| Estados extremos | game over/blackout, softlocks, entradas inválidas, falta de recursos, falhas de emulação, recuperação, exceções |
| Variantes experimentais | regra alterada, escopo, verificação, hash e condições, ground truth privado, comparação de adaptação |

## Ordem inicial de exploração (não é roteiro fornecido ao agente)
1. Boot e menus, criação de sessão, quarto/casa e área inicial.
2. Pallet Town, laboratório e arredores; primeiros deslocamentos, interações e progressão realmente acessíveis.
3. Áreas/rotas seguintes conforme progresso validado; encontros, batalhas, captura, inventário, cura.
4. Campanhas por cidade/rota, interiores, ginásios, eventos condicionais e áreas opcionais.
5. Liga, pós-game, ilhas, raridades, serviços e mecânicas restantes conforme acesso e orçamento.

## Métricas
Contagem de entidades referenciadas/verificadas/observadas/descobertas, cobertura por categoria e área, percentual somente com denominador válido, primeira/última observação, evidências por unidade, hipóteses corretas/refutadas/inconclusivas, revisões, taxa de descoberta e custo, cobertura de cenários de teste. Comparar namespace apenas no avaliador. Relatórios por campanha devem listar lacunas e não confundir progresso técnico com progresso autônomo.
