# OpenPango GitHub App

A lightweight webhook receiver service that integrates GitHub with OpenPango AI agents for automated code review and issue resolution.

## Features

- **Webhook Verification**: Secure HMAC signature verification for GitHub webhooks
- **PR Review Automation**: Automatically dispatch code review tasks when PRs are opened
- **Issue Resolution**: Respond to `@openpango` mentions in issues and comments
- **Branch Protection**: Safety checks to prevent direct pushes to main/master
- **Permission Scoping**: Configurable repository allowlist for sensitive operations

## Installation

```bash
npm install
```

## Configuration

Create a `.env` file:

```env
# Required
GITHUB_TOKEN=ghp_your_github_token
WEBHOOK_SECRET=your_webhook_secret

# Optional
PORT=3000
OPENCLAW_URL=http://localhost:3000
OPENCLAW_TOKEN=your_openclaw_token
ALLOWED_MAIN_BRANCH_REPOS=owner/repo1,owner/repo2
NODE_ENV=production
```

## GitHub App Setup

1. Create a GitHub App at Settings → Developer settings → GitHub Apps
2. Set webhook URL to `https://your-server.com/webhook`
3. Generate and download the private key
4. Configure webhook secret (same as `WEBHOOK_SECRET`)
5. Subscribe to events:
   - Pull requests
   - Issue comments
   - Pull request review comments

## Usage

### Development

```bash
npm run dev
```

### Production

```bash
npm run build
npm start
```

### Docker

```bash
docker build -t openpango-github-app .
docker run -p 3000:3000 --env-file .env openpango-github-app
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Service info |
| `/health` | GET | Health check |
| `/health/ready` | GET | Readiness check |
| `/webhook` | POST | GitHub webhook receiver |

## Triggering the Agent

### Code Review
Automatically triggered when a PR is opened. The agent will:
- Parse the diff
- Analyze code quality
- Post review comments on GitHub

### Issue Resolution
Mention `@openpango` in an issue comment:

```
@openpango fix this bug
```

Available commands:
- `@openpango fix ...` - Fix a bug
- `@openpango implement ...` - Implement a feature
- `@openpango review ...` - Request a review
- `@openpango help ...` - Get help with something

## Safety Features

- **Webhook Signature Verification**: All webhooks must be signed with `WEBHOOK_SECRET`
- **Branch Protection**: Direct pushes to main/master require explicit allowlist
- **Permission Scoping**: Repository-level access controls

## Architecture

```
┌─────────────┐     ┌─────────────────────┐     ┌──────────────┐
│   GitHub    │────▶│  Webhook Receiver   │────▶│   OpenClaw   │
│   Events    │     │  (Express Server)   │     │   Dispatcher │
└─────────────┘     └─────────────────────┘     └──────────────┘
                              │                          │
                              ▼                          ▼
                       ┌─────────────┐           ┌─────────────┐
                       │   GitHub    │           │  AI Agent   │
                       │   Service   │           │   Tasks     │
                       └─────────────┘           └─────────────┘
```

## License

MIT