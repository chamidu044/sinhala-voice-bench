# Getting the API keys

This page walks through every key the benchmark uses, where to click, and how to keep the bill near zero. Plan on about an hour the first time, mostly waiting for account verification.

**Three rules before you start**

1. Keys go only in your local `.env` file. Never paste them in chat, an issue, a screenshot or a commit. `.env` is already in `.gitignore`.
2. Set a budget alert on every cloud account the day you create it (steps below).
3. If a key ever leaks, delete it in the console and make a new one. That takes two minutes and is always the right call.

Prices and free tiers below were checked on 8 December 2026. They change; check the linked pricing pages before a big run.

| Service | Needed? | Free allowance | What a full v0.1 run uses (estimate) |
| --- | --- | --- | --- |
| Azure AI Speech | Yes | 5 audio hours STT + 0.5M characters TTS per month (F0 tier) | about 1 hour STT, well inside free |
| Amazon Transcribe | Yes | 60 minutes per month for 12 months | about 45 minutes per run |
| Amazon Bedrock | Yes | No free tier | cents (short replies) |
| Google Cloud STT | Yes | $300 credit for new accounts | about $1 per run at $0.016/min |
| Gemini API | Yes | Free tier in Google AI Studio (our guess: enough) | $0 to a few cents |
| ElevenLabs | Optional | 5 hours STT per month | inside free |
| OpenAI | Optional | None | under $1 |
| LiveKit | No key | Local server is free | $0 |
| Hugging Face | Yes | Free | $0 |

**Expected total: under $10 per full run, most of it covered by free tiers (estimate).**

---

## 1. Azure AI Speech

Gives: `AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION`

1. Sign up at https://azure.microsoft.com/free (needs a card for identity checks; the free tier doesn't charge it).
2. In the [Azure portal](https://portal.azure.com), search for **Speech service** and click **Create**.
3. Pick a resource group (create one called `svbench`), a region (**Southeast Asia** is close to Sri Lanka), any name, and pricing tier **Free F0**.
4. When it's created, open the resource, then **Keys and Endpoint** in the left menu. Copy **KEY 1** into `AZURE_SPEECH_KEY` and the **Location/Region** (for example `southeastasia`) into `AZURE_SPEECH_REGION`.
5. Budget alert: search **Cost Management**, then **Budgets**, then **Add**. Set something like $5 per month with an email alert.

## 2. AWS: Amazon Transcribe and Bedrock

Gives: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_DEFAULT_REGION`, `AWS_REGION`

1. Create an account at https://aws.amazon.com/free.
2. Don't use the root account's keys. Open **IAM** in the console, choose **Users**, then **Create user**. Name it `svbench`. Don't give it console access.
3. On the permissions step choose **Attach policies directly**, then **Create policy**, the **JSON** tab, and paste:

   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Action": [
           "transcribe:StartStreamTranscription",
           "transcribe:StartStreamTranscriptionWebSocket",
           "transcribe:StartTranscriptionJob",
           "transcribe:GetTranscriptionJob"
         ],
         "Resource": "*"
       },
       {
         "Effect": "Allow",
         "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
         "Resource": "*"
       }
     ]
   }
   ```

   Save it as `svbench-transcribe-bedrock` and attach it to the user.
4. Open the user, go to **Security credentials**, then **Create access key**, and choose **Local code**. Copy both values into `.env`. The secret is shown only once.
5. Set `AWS_DEFAULT_REGION=ap-south-1` and `AWS_REGION=ap-south-1` (Mumbai). The LiveKit AWS plugin reads `AWS_REGION` and quietly falls back to us-east-1 without it, so set both. Sinhala streaming is not offered in a few regions such as Tokyo; Mumbai is close and supported. If your account was made with AWS's newer sign-up (the console shows a **Project** name), the project is locked to one region and every other region returns 403. Use your project's region instead (for example `ap-southeast-2`, Sydney). Transcribe also needs the **Paid Plan** on that sign-up; the Free Tier blocks it.
6. Bedrock model access: open **Amazon Bedrock** in the same region. Under **Model access**, request access to **Amazon Nova 2 Lite**, the model used in `configs/llm/bedrock-nova.yaml`. If it isn't offered in Mumbai, pick a region where it is and change `AWS_DEFAULT_REGION` (Transcribe must also support Sinhala streaming there).
7. Budget alert: **Billing and Cost Management**, then **Budgets**, then **Create budget**. Use the zero-spend or $5 monthly template.

## 3. Google Cloud Speech-to-Text

Gives: `GOOGLE_APPLICATION_CREDENTIALS`, `GOOGLE_CLOUD_PROJECT`

1. Go to https://console.cloud.google.com and create a project called `svbench`. New accounts get $300 credit. Note the **Project ID** (not the name) and put it in `GOOGLE_CLOUD_PROJECT`.
2. Enable the API: search **Cloud Speech-to-Text API** in the top bar and click **Enable**.
3. Create a service account: **IAM & Admin**, then **Service Accounts**, then **Create service account**. Name it `svbench` and give it the role **Cloud Speech Client**.
4. Open the service account, go to the **Keys** tab, then **Add key**, **Create new key**, **JSON**. A file downloads.
5. Move that file somewhere outside the project folder (for example `C:\Users\you\keys\`), and put its full path in `GOOGLE_APPLICATION_CREDENTIALS`.
6. Budget alert: **Billing**, then **Budgets & alerts**, then **Create budget**.

## 4. Gemini API key (Google AI Studio)

Gives: `GOOGLE_API_KEY`

1. Open https://aistudio.google.com/apikey and sign in with your Google account.
2. Click **Create API key** and choose the `svbench` project (or let it create one).
3. Copy it into `GOOGLE_API_KEY`. This drives the fixed LLM (Gemini Flash) and the Gemini Live pipeline.

## 5. ElevenLabs (optional)

Gives: `ELEVEN_API_KEY`

1. Sign up at https://elevenlabs.io (the free plan is fine).
2. Click your profile, then **API Keys** (or open https://elevenlabs.io/app/settings/api-keys) and create a key. If it asks for permissions, enable speech-to-text and text-to-speech.

## 6. OpenAI (optional)

Gives: `OPENAI_API_KEY`. Only needed if you enable `configs/stt/openai.yaml.disabled`. Create a key at https://platform.openai.com/api-keys and set a monthly usage limit under **Limits**.

## 7. Hugging Face

Gives: `HF_TOKEN`

1. Sign up at https://huggingface.co.
2. Open https://huggingface.co/settings/tokens and create a **Write** token, so you can upload the test set.
3. Create the dataset as **private** until launch day.

## 8. LiveKit (no key)

For benchmarking, run LiveKit on your own machine. It is free, and it keeps cloud network variation out of the latency numbers.

- Install the server by following https://docs.livekit.io/home/self-hosting/local/. On macOS that's `brew install livekit`; on Windows, download `livekit-server` from the LiveKit GitHub releases page.
- Start it with `livekit-server --dev`. The defaults in `.env.example` (`devkey` / `secret`) already match.

---

## Check your setup

```bash
uv run svbench check-env
```

This prints which keys are set (never their values). Then run the smoke test in [getting-started.md](getting-started.md).
