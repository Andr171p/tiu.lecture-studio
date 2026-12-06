import { AppShell } from '@/app/layouts/app-shell';
import { ProjectWorkspace } from '@/app/layouts/project-workspace';
import { RequireAuth } from '@/features/auth';
import { lazy } from 'react';
import { createBrowserRouter, Navigate } from 'react-router-dom';

const ProjectsListPage = lazy(() =>
  import('@/pages/projects/projects-list-page').then((m) => ({ default: m.ProjectsListPage })),
);
const ProjectCreatePage = lazy(() =>
  import('@/pages/projects/project-create-page').then((m) => ({ default: m.ProjectCreatePage })),
);
const ProjectSetupPage = lazy(() =>
  import('@/pages/project-setup/project-setup-page').then((m) => ({ default: m.ProjectSetupPage })),
);
const ProjectAnalysisPage = lazy(() =>
  import('@/pages/project-analysis/project-analysis-page').then((m) => ({
    default: m.ProjectAnalysisPage,
  })),
);
const ProjectEditorPage = lazy(() =>
  import('@/pages/project-editor/project-editor-page').then((m) => ({ default: m.ProjectEditorPage })),
);
const ProjectProductionPage = lazy(() =>
  import('@/pages/project-production/project-production-page').then((m) => ({
    default: m.ProjectProductionPage,
  })),
);

export const router = createBrowserRouter([
  {
    path: '/',
    element: (
      <RequireAuth>
        <AppShell />
      </RequireAuth>
    ),
    children: [
      { index: true, element: <Navigate to="/projects" replace /> },
      { path: 'projects', element: <ProjectsListPage /> },
      { path: 'projects/new', element: <ProjectCreatePage /> },
      {
        path: 'projects/:id',
        element: <ProjectWorkspace />,
        children: [
          { index: true, element: <Navigate to="setup" replace /> },
          { path: 'setup', element: <ProjectSetupPage /> },
          { path: 'analysis', element: <ProjectAnalysisPage /> },
          { path: 'editor', element: <ProjectEditorPage /> },
          { path: 'production', element: <ProjectProductionPage /> },
        ],
      },
    ],
  },
]);