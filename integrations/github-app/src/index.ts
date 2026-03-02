/**
 * GitHub App Webhook Receiver for OpenPango
 * 
 * This service receives GitHub webhook events and dispatches
 * tasks to OpenPango AI agents for code review and issue resolution.
 */

import express, { Request, Response, NextFunction } from 'express';
import dotenv from 'dotenv';
import { WebhookRouter } from './routes/webhook';
import { HealthRouter } from './routes/health';
import { errorHandler } from './middleware/errorHandler';
import { requestLogger } from './middleware/requestLogger';

dotenv.config();

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(express.json());
app.use(requestLogger);

// Routes
app.use('/webhook', WebhookRouter);
app.use('/health', HealthRouter);

// Root endpoint
app.get('/', (_req: Request, res: Response) => {
  res.json({
    name: 'OpenPango GitHub App',
    version: '1.0.0',
    status: 'running',
    endpoints: {
      webhook: '/webhook',
      health: '/health'
    }
  });
});

// Error handling
app.use(errorHandler);

// 404 handler
app.use((_req: Request, res: Response) => {
  res.status(404).json({ error: 'Not found' });
});

app.listen(PORT, () => {
  console.log(`🚀 OpenPango GitHub App listening on port ${PORT}`);
  console.log(`📡 Webhook endpoint: http://localhost:${PORT}/webhook`);
  console.log(`❤️  Health check: http://localhost:${PORT}/health`);
});

export default app;