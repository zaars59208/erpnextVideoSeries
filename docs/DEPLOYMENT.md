# Deployment

"Deployment" here means configuring GitHub, Cloudflare, the AI/TTS providers and YouTube so
the cloud workflows can run. Configure each item only when its phase arrives.

## Phase 1: now

1. Create a GitHub repository (private or public, see the cost notes in ARCHITECTURE § 5) and push this project.
2. **Settings → Actions → General:** allow GitHub Actions, and set *Workflow permissions* to **Read repository contents**.
3. Nothing else. CI and the brand preview need no secrets.

## Later phases: secrets and settings

| Phase | Name | Type | Value |
|---|---|---|---|
| 5 | `GROQ_API_KEY` | Secret | Groq API key from console.groq.com (free plan) |
| 5 | `EVF_LLM_MODEL` | Variable | optional; `openai/gpt-oss-120b` (default) |
| 6 | `EVF_AZURE_SPEECH_KEY`, `EVF_AZURE_SPEECH_REGION` | Secret / Variable | Azure AI Speech resource |
| 6 | `EVF_TTS_VOICE` | Variable | `ur-PK-UzmaNeural` or `ur-PK-AsadNeural` |
| 7 | `EVF_R2_ACCOUNT_ID`, `EVF_R2_BUCKET` | Variable | Cloudflare account id, bucket name |
| 7 | `EVF_R2_ACCESS_KEY_ID`, `EVF_R2_SECRET_ACCESS_KEY` | Secret | R2 API token scoped to that bucket only |
| 8 | `ERPNEXT_DEMO_ADMIN_PASSWORD` | Secret | Only if you use a hosted demo site |
| 9 | `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN` | Secret | OAuth client plus a refresh token for the channel |

**Environments:** in Phase 9, create the environment **`production`** with **required reviewers =
you**. `publish-youtube.yml` runs only inside it, so every publish waits for your click.

## Cloudflare R2 (Phase 7)

Create the bucket `erpnext-urdu` and an API token limited to Object Read & Write on that bucket.
Add a lifecycle rule to delete `*/previews/*` after 30 days. Keep the bucket private, because
review links are presigned URLs.

## YouTube (Phase 9)

Create a Google Cloud project, enable *YouTube Data API v3*, and configure the OAuth consent screen.
Set it to **In production**: refresh tokens for apps left in *Testing* expire after 7 days. Uploads
are private. You make a video public in YouTube Studio after the final check.
