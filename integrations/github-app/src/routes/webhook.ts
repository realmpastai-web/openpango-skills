/**
 * Webhook route handler for GitHub events
 */

import { Router, Request, Response } from 'express';
import { verifyWebhookSignature } from '../utils/verifySignature';
import { GitHubService } from '../services/github';
import { OpenClawDispatcher } from '../services/openclaw';
import { logger } from '../utils/logger';

const router = Router();
const githubService = new GitHubService();
const openclawDispatcher = new OpenClawDispatcher();

/**
 * POST /webhook - Receive GitHub webhook events
 */
router.post('/', async (req: Request, res: Response): Promise<void> => {
  try {
    // Verify webhook signature
    const signature = req.headers['x-hub-signature-256'] as string;
    const payload = JSON.stringify(req.body);
    
    if (!verifyWebhookSignature(payload, signature)) {
      logger.warn('Invalid webhook signature');
      res.status(401).json({ error: 'Invalid signature' });
      return;
    }

    const event = req.headers['x-github-event'] as string;
    const action = req.body.action;

    logger.info(`Received GitHub event: ${event}.${action}`);

    switch (event) {
      case 'pull_request':
        await handlePullRequest(req.body);
        break;
      
      case 'issue_comment':
        await handleIssueComment(req.body);
        break;
      
      case 'pull_request_review_comment':
        await handleReviewComment(req.body);
        break;
      
      default:
        logger.info(`Unhandled event type: ${event}`);
    }

    res.status(200).json({ received: true });
  } catch (error) {
    logger.error('Error processing webhook:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

/**
 * Handle pull request events
 */
async function handlePullRequest(payload: any): Promise<void> {
  const { action, pull_request, repository } = payload;

  // Only process opened or synchronized PRs
  if (action !== 'opened' && action !== 'synchronize') {
    return;
  }

  // Skip if PR targets main/master directly (safety check)
  const baseRef = pull_request.base.ref;
  if (baseRef === 'main' || baseRef === 'master') {
    const isAllowed = await checkBranchProtection(repository, baseRef);
    if (!isAllowed) {
      logger.warn(`Skipping PR #${pull_request.number} - targets protected branch ${baseRef}`);
      return;
    }
  }

  // Fetch the diff
  const diff = await githubService.getPullRequestDiff(
    repository.full_name,
    pull_request.number
  );

  // Dispatch code review task to OpenClaw
  await openclawDispatcher.dispatchCodeReview({
    repository: repository.full_name,
    prNumber: pull_request.number,
    prTitle: pull_request.title,
    prBody: pull_request.body,
    author: pull_request.user.login,
    branch: pull_request.head.ref,
    baseBranch: pull_request.base.ref,
    diff: diff,
    commitSha: pull_request.head.sha
  });

  logger.info(`Dispatched code review for PR #${pull_request.number} in ${repository.full_name}`);
}

/**
 * Handle issue comment events (for @openpango mentions)
 */
async function handleIssueComment(payload: any): Promise<void> {
  const { action, comment, issue, repository } = payload;

  // Only process new comments
  if (action !== 'created') {
    return;
  }

  // Check for @openpango mention
  const mentionRegex = /@openpango\s+(fix|implement|review|help)\s+(.*)/i;
  const match = comment.body.match(mentionRegex);

  if (!match) {
    return;
  }

  const [, command, description] = match;

  // Determine task type from command
  let taskType: 'fix' | 'implement' | 'review' | 'help' = 'help';
  switch (command.toLowerCase()) {
    case 'fix':
      taskType = 'fix';
      break;
    case 'implement':
      taskType = 'implement';
      break;
    case 'review':
      taskType = 'review';
      break;
  }

  // Dispatch task to OpenClaw
  await openclawDispatcher.dispatchTask({
    type: taskType,
    repository: repository.full_name,
    issueNumber: issue.number,
    issueTitle: issue.title,
    issueBody: issue.body,
    comment: comment.body,
    description: description || issue.title,
    requester: comment.user.login,
    branch: `openpango-fix-${issue.number}`
  });

  logger.info(`Dispatched ${taskType} task for issue #${issue.number} in ${repository.full_name}`);
}

/**
 * Handle PR review comment events
 */
async function handleReviewComment(payload: any): Promise<void> {
  const { action, comment, pull_request, repository } = payload;

  if (action !== 'created') {
    return;
  }

  // Check for @openpango mention in review comments
  const mentionRegex = /@openpango/i;
  if (!mentionRegex.test(comment.body)) {
    return;
  }

  await openclawDispatcher.dispatchReviewResponse({
    repository: repository.full_name,
    prNumber: pull_request.number,
    commentBody: comment.body,
    commentPath: comment.path,
    commentPosition: comment.position,
    reviewer: comment.user.login
  });

  logger.info(`Dispatched review response for PR #${pull_request.number}`);
}

/**
 * Check if branch protection allows agent actions
 */
async function checkBranchProtection(repository: any, branch: string): Promise<boolean> {
  // In production, this would check actual branch protection rules
  // For safety, require explicit allowlist for main/master
  const allowedRepos = (process.env.ALLOWED_MAIN_BRANCH_REPOS || '').split(',');
  return allowedRepos.includes(repository.full_name);
}

export { router as WebhookRouter };