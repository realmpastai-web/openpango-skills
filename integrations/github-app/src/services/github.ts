/**
 * GitHub API Service
 * 
 * Handles interactions with GitHub API for fetching diffs,
 * creating branches, and submitting PRs.
 */

import { Octokit } from '@octokit/rest';
import { logger } from '../utils/logger';

export class GitHubService {
  private octokit: Octokit;

  constructor() {
    this.octokit = new Octokit({
      auth: process.env.GITHUB_TOKEN,
    });
  }

  /**
   * Get the diff for a pull request
   */
  async getPullRequestDiff(repo: string, prNumber: number): Promise<string> {
    try {
      const [owner, repoName] = repo.split('/');
      
      const response = await this.octokit.rest.pulls.get({
        owner,
        repo: repoName,
        pull_number: prNumber,
        mediaType: {
          format: 'diff'
        }
      });

      return response.data as unknown as string;
    } catch (error) {
      logger.error(`Failed to get PR diff for ${repo}#${prNumber}:`, error);
      throw error;
    }
  }

  /**
   * Get file content from a repository
   */
  async getFileContent(repo: string, path: string, ref: string): Promise<string> {
    try {
      const [owner, repoName] = repo.split('/');
      
      const response = await this.octokit.rest.repos.getContent({
        owner,
        repo: repoName,
        path,
        ref
      });

      if ('content' in response.data) {
        return Buffer.from(response.data.content, 'base64').toString('utf-8');
      }

      throw new Error('Not a file');
    } catch (error) {
      logger.error(`Failed to get file content for ${repo}/${path}:`, error);
      throw error;
    }
  }

  /**
   * Create a new branch from a base branch
   */
  async createBranch(repo: string, newBranch: string, baseBranch: string): Promise<void> {
    try {
      const [owner, repoName] = repo.split('/');
      
      // Get the SHA of the base branch
      const { data: refData } = await this.octokit.rest.git.getRef({
        owner,
        repo: repoName,
        ref: `heads/${baseBranch}`
      });

      // Create new branch
      await this.octokit.rest.git.createRef({
        owner,
        repo: repoName,
        ref: `refs/heads/${newBranch}`,
        sha: refData.object.sha
      });

      logger.info(`Created branch ${newBranch} in ${repo}`);
    } catch (error) {
      logger.error(`Failed to create branch ${newBranch} in ${repo}:`, error);
      throw error;
    }
  }

  /**
   * Update file content in a repository
   */
  async updateFile(
    repo: string,
    path: string,
    content: string,
    message: string,
    branch: string,
    sha?: string
  ): Promise<void> {
    try {
      const [owner, repoName] = repo.split('/');

      // If SHA not provided, get it
      if (!sha) {
        const { data } = await this.octokit.rest.repos.getContent({
          owner,
          repo: repoName,
          path,
          ref: branch
        });
        
        if ('sha' in data) {
          sha = data.sha;
        }
      }

      await this.octokit.rest.repos.createOrUpdateFileContents({
        owner,
        repo: repoName,
        path,
        message,
        content: Buffer.from(content).toString('base64'),
        branch,
        sha
      });

      logger.info(`Updated file ${path} in ${repo}`);
    } catch (error) {
      logger.error(`Failed to update file ${path} in ${repo}:`, error);
      throw error;
    }
  }

  /**
   * Create a pull request
   */
  async createPullRequest(
    repo: string,
    title: string,
    body: string,
    head: string,
    base: string
  ): Promise<number> {
    try {
      const [owner, repoName] = repo.split('/');
      
      const { data } = await this.octokit.rest.pulls.create({
        owner,
        repo: repoName,
        title,
        body,
        head,
        base
      });

      logger.info(`Created PR #${data.number} in ${repo}`);
      return data.number;
    } catch (error) {
      logger.error(`Failed to create PR in ${repo}:`, error);
      throw error;
    }
  }

  /**
   * Post a comment on an issue or PR
   */
  async postComment(repo: string, issueNumber: number, body: string): Promise<void> {
    try {
      const [owner, repoName] = repo.split('/');
      
      await this.octokit.rest.issues.createComment({
        owner,
        repo: repoName,
        issue_number: issueNumber,
        body
      });

      logger.info(`Posted comment on ${repo}#${issueNumber}`);
    } catch (error) {
      logger.error(`Failed to post comment on ${repo}#${issueNumber}:`, error);
      throw error;
    }
  }

  /**
   * Clone a repository (returns the repo URL for cloning)
   */
  getCloneUrl(repo: string): string {
    const token = process.env.GITHUB_TOKEN;
    return `https://${token}@github.com/${repo}.git`;
  }
}