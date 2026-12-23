# 廣東話台語 Cantonese Taiwanese Live

Live Cantonese and Taiwanese to Mandarin interpreter for iPhone: https://s61001234.github.io/canto-live/

- Google Gemini or Qwen writes down the speech. Google Gemini translates it.
- Taiwanese (Hokkien) with Google works one phrase at a time, because Google's live service does not list it.
- Breeze (Taiwanese only) uses a Hugging Face Space running MediaTek's Breeze-ASR-26, and falls back to Google.
- Keys are never stored in this project. The Google key stays in the browser. The Qwen key stays in the relay.
- Qwen Live 翻譯 uses Alibaba's qwen3.8-livetranslate-flash-realtime (Singapore). It detects the language, shows captions and reads the Mandarin aloud, with a running cost estimate and a time limit. If it fails, Google takes over.
- Both Qwen options need the small relay in `relay/`, because a web page cannot sign in to Qwen's live service by itself. The relay holds the key as a secret, needs a passcode, and stores nothing.
- Relay paths: `/live` = Qwen speech-to-text (`QWEN_URL`), `/lt` = Qwen LiveTranslate (`QWEN_LT_URL`), `/check?m=lt` = passcode and key test.
- `vendor/opencc/` is OpenCC-JS (MIT), used to show Qwen's Mandarin in Traditional characters.

[![Deploy to Cloudflare](https://deploy.workers.cloudflare.com/button)](https://deploy.workers.cloudflare.com/?url=https://github.com/s61001234/canto-live/tree/main/relay)
