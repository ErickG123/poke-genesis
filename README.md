# PokéGenesis

PokéGenesis é um laboratório local para observação visual, experimentos e descoberta de mecânicas em Pokémon FireRed. O repositório reúne uma aplicação desktop Tauri/Angular, ferramentas Python e contratos de evidência versionados.

## Estado atual

O projeto ainda não é um produto completo. As fases PG-00 a PG-07 e PG-09 foram aprovadas nos critérios documentados; PG-08 e PG-10 a PG-31 permanecem parciais, com gates reais de jogo, treinamento, avaliação e segurança ainda abertos. A cobertura observada de gameplay continua `0/unknown`. Consulte [status e evidências](docs/STATUS.md) antes de interpretar qualquer funcionalidade.

O desktop atual permite navegar documentos locais allowlisted. O adapter mGBA foi validado em smoke/lifecycle assistidos. Não há alegação de agente que complete o jogo, benchmark científico de gameplay, modelo treinado ou mapa completo.

## Começar no Windows

Leia o [manual do usuário](docs/operations/manual-do-usuario.md) e [instalação e comandos](docs/operations/instalacao-e-comandos.md). Diagnóstico e testes Python:

```powershell
python scripts/pg.py doctor
python scripts/pg.py test
```

Desktop de desenvolvimento, na pasta `apps/desktop/`:

```powershell
npm ci
npm run start -- --host 127.0.0.1
```

O app desktop usa documentação embarcada do snapshot local. Sessões reais dependem de iniciar mGBA e seguir os guias da fase apropriada; não carregue uma ROM/save em ferramenta diferente do caminho documentado.

## Dados e segurança

A ROM original e o save pertencem ao usuário, permanecem locais e nunca entram no Git. Não envie ROM, save, frame, dump, dataset ou modelo a serviços externos. Conteúdo privado fica em `.local/`; use o [backup seletivo PG-31](docs/operations/backup-restore-pg31.md), que exige selecionar uma pasta e não criptografa o ZIP.

Visões de referência, observações do agente, hipóteses e oráculo são namespaces distintos. Contratos locais são controles da aplicação e não isolamento forte contra outro processo sob a mesma conta Windows. Veja o [threat model](docs/security/PG-06-threat-model.md) e a [auditoria PG-31](docs/security/PG-31-audit.md).

## Para pesquisa e desenvolvimento

- [Protocolo geral](01-PROTOCOLO-GERAL.md)
- [Especificações e decisões](docs/specifications/README.md) e [ADRs](docs/adr/README.md)
- [Cobertura observada](docs/game/cobertura.md)
- [Guia de pesquisa local](docs/research/guia-pesquisa.md)
- [Checklist de release](docs/security/PG-31-release-checklist.md)

O CI usa fixtures sintéticas e não precisa da ROM. Resultado sintético valida software e não substitui execução real ou evidência científica.

PokéGenesis é um projeto independente, sem afiliação ou aprovação oficial da Nintendo, The Pokémon Company ou Game Freak. O repositório ainda não declara uma licença pública de distribuição; consulte os avisos de dependências antes de redistribuir qualquer pacote.
