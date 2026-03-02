/**
 * OpenClaw Dispatcher Service
 * 
 * Dispatches tasks to OpenClaw agents via HTTP API or message queue.
 */

import axios from 'axios';
import { logger } from '../utils/logger';

interface CodeReviewTask {
  repository: string;
  prNumber: number;
  prTitle: string;
  prBody: string;
  author: string;
  branch: string;
  baseBranch: string;
  diff: string;
  commitSha: string;
}

interface IssueTask {
  type: 'fix' | 'implement' | 'review' | 'help';
  repository: string;
  issueNumber: number;
  issueTitle: string;
  issueBody: string;
  comment: string;
  description: string;
  requester: string;
  branch: string;
}

interface ReviewResponseTask {
  repository: string;
  prNumber: number;
  commentBody: string;
  commentPath: string;
  commentPosition: number;
  reviewer: string;
}

export class OpenClawDispatcher {
  private openclawUrl: string;
  private openclawToken: string;

  constructor() {
    this.openclawUrl = process.env.OPENCLAW_URL || 'http://localhost:3000';
    this.openclawToken = process.env.OPENCLAW_TOKEN || '';
  }

  /**
   * Dispatch a code review task to OpenClaw
   */
  async dispatchCodeReview(task: CodeReviewTask): Promise<void> {
    try {
      const payload = {
        type: 'code_review',
        priority: 'normal',
        data: {
          ...task,
          instructions: `
Review this pull request and provide constructive feedback:
- Repository: ${task.repository}
- PR #${task.prNumber}: ${task.prTitle}
- Author: ${task.author}
- Branch: ${task.branch} → ${task.baseBranch}

Please analyze the diff for:
1. Code quality and best practices
2. Potential bugs or issues
3. Security concerns
4. Performance implications
5. Test coverage

Provide specific, actionable feedback.
          `.trim()
        }
      };

      await this.sendToOpenClaw(payload);
      logger.info(`Dispatched code review task for PR #${task.prNumber}`);
    } catch (error) {
      logger.error('Failed to dispatch code review task:', error);
      throw error;
    }
  }

  /**
   * Dispatch an issue fix/implement task to OpenClaw
   */
  async dispatchTask(task: IssueTask): Promise<void> {
    try {
      const actionMap: Record<string, string> = {
        fix: 'fix the bug described',
        implement: 'implement the feature requested',
        review: 'review and provide feedback on',
        help: 'help with'
      };

      const payload = {
        type: `issue_${task.type}`,
        priority: 'high',
        data: {
          ...task,
          instructions: `
You have been summoned to ${actionMap[task.type]}:
- Repository: ${task.repository}
- Issue #${task.number}: ${task.issueTitle}
- Requested by: ${task.requester}

Task: ${task.description}

Please:
1. Clone the repository
2. Create a branch: ${task.branch}
3. ${task.type === 'fix' ? 'Fix the issue' : task.type === 'implement' ? 'Implement the feature' : 'Analyze and respond'}
4. Submit a PR back to the repository

Do NOT push directly to main/master branches.
          `.trim()
        }
      };

      await this.sendToOpenClaw(payload);
      logger.info(`Dispatched ${task.type} task for issue #${task.issueNumber}`);
    } catch (error) {
      logger.error('Failed to dispatch task:', error);
      throw error;
    }
  }

  /**
   * Dispatch a review response task to OpenClaw
   */
  async dispatchReviewResponse(task: ReviewResponseTask): Promise<void> {
    try {
      const payload = {
        type: 'review_response',
        priority: 'normal',
        data: {
          ...task,
          instructions: `
Respond to this review comment:
- Repository: ${task.repository}
- PR #${task.prNumber}
- Reviewer: ${task.reviewer}
- File: ${task.commentPath} (line ${task.commentPosition})

Comment: ${task.commentBody}

Please address the feedback appropriately.
          `.trim()
        }
      };

      await this.sendToOpenClaw(payload);
      logger.info(`Dispatched review response for PR #${task.prNumber}`);
    } catch (error) {
      logger.error('Failed to dispatch review response:', error);
      throw error;
    }
  }

  /**
   * Send task payload to OpenClaw endpoint
   */
  private async sendToOpenClaw(payload: any): Promise<void> {
    const endpoint = `${this.openclawUrl}/api/tasks`;
    
    try {
      await axios.post(endpoint, payload, {
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${this.openclawToken}`
        },
        timeout: 10000
      });
    } catch (error) {
      if (axios.isAxiosError(error)) {
        // If OpenClaw endpoint is not available, log for retry
        logger.warn(`OpenClaw endpoint unavailable (${error.code}), queuing for retry`);
        await this.queueForRetry(payload);
      } else {
        throw error;
      }
    }
  }

  /**
   * Queue task for retry when OpenClaw is unavailable
   */
  private async queueForRetry(payload: any): Promise<void> {
    // In production, this would use Redis or a message queue
    // For now, log to console for manual processing
    logger.info('Task queued for retry:', JSON.stringify(payload, null, 2));
  }
}