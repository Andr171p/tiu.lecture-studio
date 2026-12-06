import { z } from 'zod';

export const createProjectSchema = z.object({
  title: z.string().min(1, 'Укажите название'),
  description: z.string().optional(),
});

export const projectSetupSchema = z.object({
  targetDurationMinutes: z.number().min(5).max(180).optional(),
  topics: z.string().optional(),
  tone: z.string().optional(),
});

export type CreateProjectForm = z.infer<typeof createProjectSchema>;
export type ProjectSetupForm = z.infer<typeof projectSetupSchema>;