# Full Stack Interview Trainer

Telegram bot for Full Stack interview prep and technical English practice. 500 questions, each with a translation, code example, explanation, tip and key terms.

**Bot:** [t.me/FullStackInterviewTrainerBot](https://t.me/FullStackInterviewTrainerBot)

Topics: PHP, JavaScript, HTML, CSS, SQL, React, backend and APIs, algorithms, architecture and security, Git, Linux and Docker.

## Run it yourself

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy the token.

2. Install:

   ```bash
   git clone https://github.com/36ar2r-ctrl/interview-bot.git
   cd interview-bot
   python3 -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Create a `.env` file next to `main.py`:

   ```env
   BOT_TOKEN=your_token_here
   ```

   Optional: `SUPPORT_CARD` and `CONTACT_EMAIL` for the ❤️ and ✉️ buttons.

4. Start:

   ```bash
   python main.py
   ```

## Editing questions

Edit a topic file (for example `sql.json`), run `python merge.py` to rebuild `questions.json`, then restart the bot.

## Stack

Python, python-telegram-bot, JSON.
