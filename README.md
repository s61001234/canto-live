# Canto Live

Live Cantonese to Mandarin interpreter for iPhone: https://s61001234.github.io/canto-live/

- Google Gemini or Qwen writes down the speech. Google Gemini translates it.
- Keys are never stored in this project. The Google key stays in the browser. The Qwen key stays in the relay.
- The Qwen option needs the small relay in `relay/`, because a web page cannot sign in to Qwen's live service by itself.

[![Deploy to Cloudflare](https://deploy.workers.cloudflare.com/button)](https://deploy.workers.cloudflare.com/?url=https://github.com/s61001234/canto-live/tree/main/relay)
