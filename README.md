# 廣東話台語 Cantonese Taiwanese Live

Live Cantonese and Taiwanese to Mandarin interpreter for iPhone: https://s61001234.github.io/canto-live/

- Google Gemini or Qwen writes down the speech. Google Gemini translates it.
- Taiwanese (Hokkien) with Google works one phrase at a time, because Google's live service does not list it.
- Breeze (Taiwanese only) uses a Hugging Face Space running MediaTek's Breeze-ASR-26, and falls back to Google.
- Keys are never stored in this project. The Google key stays in the browser. The Qwen key stays in the relay.
- The Qwen option needs the small relay in `relay/`, because a web page cannot sign in to Qwen's live service by itself.

[![Deploy to Cloudflare](https://deploy.workers.cloudflare.com/button)](https://deploy.workers.cloudflare.com/?url=https://github.com/s61001234/canto-live/tree/main/relay)
