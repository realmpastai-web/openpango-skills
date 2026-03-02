/**
 * Health check routes
 */

import { Router, Request, Response } from 'express';

const router = Router();

router.get('/', (_req: Request, res: Response) => {
  res.json({
    status: 'healthy',
    timestamp: new Date().toISOString(),
    version: '1.0.0',
    uptime: process.uptime()
  });
});

router.get('/ready', (_req: Request, res: Response) => {
  // Check required environment variables
  const required = ['GITHUB_TOKEN', 'WEBHOOK_SECRET'];
  const missing = required.filter(key => !process.env[key]);
  
  if (missing.length > 0) {
    res.status(503).json({
      status: 'not ready',
      missing: missing
    });
    return;
  }
  
  res.json({ status: 'ready' });
});

export { router as HealthRouter };