import { ProjectStageNav } from '@/features/projects/components/project-stage-nav';
import { useProject } from '@/features/projects/queries';
import { Badge } from '@/shared/ui/badge';
import { Spinner } from '@/shared/ui/spinner';
import { Link, Outlet, useParams } from 'react-router-dom';

export function ProjectWorkspace() {
  const { id } = useParams<{ id: string }>();
  const { data: project, isLoading, isError } = useProject(id);

  if (!id) {
    return null;
  }

  if (isLoading) {
    return (
      <div className="flex items-center gap-2 text-[var(--muted)]">
        <Spinner className="size-4" />
        Загрузка проекта…
      </div>
    );
  }

  if (isError || !project) {
    return (
      <p className="text-[var(--danger)]">
        Проект не найден. <Link to="/projects">К списку</Link>
      </p>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-semibold">{project.title}</h1>
          {project.description ? (
            <p className="text-sm text-[var(--muted)]">{project.description}</p>
          ) : null}
        </div>
        {project.stage ? <Badge tone="accent">Этап: {project.stage}</Badge> : null}
      </div>
      <ProjectStageNav />
      <Outlet />
    </div>
  );
}