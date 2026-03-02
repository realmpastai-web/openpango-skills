/**
 * Webhook signature verification utility
 */

import crypto from 'crypto';
import { logger } from './logger';

/**
 * Verify GitHub webhook signature
 * @param payload - Raw request body
 * @param signature - X-Hub-Signature-256 header value
 */
export function verifyWebhookSignature(payload: string, signature: string): boolean {
  const secret = process.env.WEBHOOK_SECRET;
  
  if (!secret) {
    logger.error('WEBHOOK_SECRET not configured');
    return false;
  }

  if (!signature) {
    logger.warn('No signature provided');
    return false;
  }

  const expectedSignature = 'sha256=' + crypto
    .createHmac('sha256', secret)
    .update(payload, 'utf-8')
    .digest('hex');

  try {
    return crypto.timingSafeEqual(
      Buffer.from(signature),
      Buffer.from(expectedSignature)
    );
  } catch (error) {
    logger.error('Signature verification failed:', error);
    return false;
  }
}