import { sql } from 'kysely';

import { db } from '../db/database.js';
import { codedError } from '../lib/utils.js';

type HealthStatus = 'ok' | 'degraded';
type DatabaseStatus = 'ok' | 'error';

export type HealthReport = {
  status: HealthStatus;
  timestamp: string;
  services: {
    api: 'ok';
    database: DatabaseStatus;
  };
};

async function throwHealthTestError(): Promise<never> {
  await Promise.resolve();
  throw codedError('HEALTH_TEST_ERROR', 'Intentional health diagnostic failure.');
}

export async function testHealthErrorStack(): Promise<never> {
  return await throwHealthTestError();
}

export async function getHealthReport(): Promise<HealthReport> {
  const timestamp = new Date().toISOString();
  try {
    const result = await sql<{ alive: number }>`select 1 as alive`.execute(db);
    const databaseStatus: DatabaseStatus = result.rows[0]?.alive === 1 ? 'ok' : 'error';

    // Return the status from the database probe.
    return {
      status: databaseStatus === 'ok' ? 'ok' : 'degraded',
      timestamp,
      services: {
        api: 'ok',
        database: databaseStatus
      }
    };
  } catch {
    return {
      status: 'degraded',
      timestamp,
      services: {
        api: 'ok',
        database: 'error'
      }
    };
  }
}
