# Desenvolvimento Android e evidências

Tooling recuperado de [BotecoPRO](https://github.com/marcelo-m7/BotecoPRO/tree/ebd42db4c2e9fa4fb1258c52fb07003a97fb03a7/scripts), adaptado ao gitlink `app/`. Não contém código de aplicação; a jornada e o driver Flutter continuam no subrepo. Requer Python 3.10+ sem dependências externas; Flutter/Dart, Java e Android são necessários apenas para comandos nativos. As versões estão em `toolchain.json` e o perfil em `profiles/android.json`.

```sh
make bootstrap
make check
make doctor
make tooling-test
make android-doctor
make mobile-check
make verify
```

`make doctor` verifica o workspace; `make android-doctor` diagnostica a toolchain. `make verify` executa os testes da CLI, formatação dos arquivos conectados, analyzer, testes Flutter, build Web sem credenciais e APK de debug; não inicia emulador. O Web não é alvo da conexão direta autenticada.

## Android isolado

Use um AVD descartável ou dispositivo de teste dedicado sem dados reais. O package de desenvolvimento é `com.example.botecopro`; o fluxo pode instalar/substituir o APK e limpar dados durante a jornada. Não use dispositivo de produção. Crie o AVD explicitamente conforme o perfil JSON; não são instaladas imagens de sistema automaticamente.

```sh
python3 scripts/botecopro.py android-smoke --device SERIAL
python3 scripts/botecopro.py android-integration --avd botecopro_pixel_api_36 --repeat 3
make android-evidence ANDROID_REPEAT=3
make evidence-audit
make report
```

Se houver vários dispositivos, selecione o serial/AVD de forma explícita. A jornada sintética usa um transporte in-memory read-only e namespaces de storage exclusivos: conexão, catálogo, comanda local, mesa, perda de rede, restauração e reconexão. Requer zero tentativas de escrita e as nove capturas assertadas; não prova conectividade com Odoo local real, fiscalidade ou recuperação de processo Android.

Resultados em `.artifacts/evidence/<RUN_ID>/`: manifest e relatórios JSON/Markdown, logs, screenshots com hashes, commit do superproject e do app. Arquivos ficam ignorados pelo Git. Logs e imagens podem conter dados sensíveis mesmo em testes; o scanner textual é apenas um filtro parcial. **Não publique artefatos nem use um dispositivo pessoal/real para a jornada.** O modo de captura real permanece explícito via CLI, local e sujeito a revisão humana; não é necessário para nenhuma validação normal.

A CI do workspace executa os testes Python da CLI e valida o checkout, sem emulador nem credenciais. A CI nativa do app continua independente. Reativar a execução Android em runner isolado e validar a privacidade dos artefatos antes de publicação/transferência.

Comandos e opções adicionais: `python3 scripts/botecopro.py --help`.
