# GirlFit · Termos e Privacidade

Páginas públicas do app GirlFit:

- Termos de Uso: https://pedrogoat23.github.io/girlfit-legal/termos/
- Política de Privacidade: https://pedrogoat23.github.io/girlfit-legal/privacidade/
- Terms of Use (English): https://pedrogoat23.github.io/girlfit-legal/en/terms/
- Privacy Policy (English): https://pedrogoat23.github.io/girlfit-legal/en/privacy/
- Términos de Uso (Español): https://pedrogoat23.github.io/girlfit-legal/es/terminos/
- Política de Privacidad (Español): https://pedrogoat23.github.io/girlfit-legal/es/privacidad/

Os textos ficam em `fonte/` (português), `fonte/en/` e `fonte/es/`. Mudou um, mude os três. As outras línguas ficam em `fonte/<lingua>/terms.md` e `privacy.md` (traduzidas do inglês) e viram `/<lingua>/terms/` e `/<lingua>/privacy/`; os textos fixos da página de cada uma (menu, sumário…) ficam em `scripts/linguas.json`. Depois de mudar um texto, gere as páginas de novo:

```
python3 -I scripts/build.py
```
