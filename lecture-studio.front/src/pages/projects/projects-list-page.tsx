import { useProjects } from '@/features/projects/queries';
import { Button } from '@/shared/ui/button';
import { Card, CardBody } from '@/shared/ui/card';
import { Spinner } from '@/shared/ui/spinner';
import { Plus } from 'lucide-react';
import { Link } from 'react-router-dom';

export function ProjectsListPage() {
  const { data, isLoading, isError } = useProjects();

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Проекты</h1>
          <p className="text-sm text-[var(--muted)]">Создавайте видеолекции из учебных материалов</p>
        </div>
        <Link to="/projects/new">
          <Button>
            <Plus className="size-4" aria-hidden />
            Новый проект
          </Button>
        </Link>
      </div>

      {isLoading ? (
        <div className="flex items-center gap-2 text-[var(--muted)]">
          <Spinner className="size-4" />
          Загрузка проектов…
        </div>
      ) : null}

      {isError ? <p className="text-[var(--danger)]">Не удалось загрузить проекты</p> : null}

      <ul className="grid gap-3 sm:grid-cols-2">
        {data?.map((project) => (
          <li key={project.id}>
            <Link to={`/projects/${project.id}/setup`}>
              <Card className="transition-shadow hover:shadow-md">
                <CardBody>
                  <h2 className="font-semibold">{project.title}</h2>
                  {project.description ? (
                    <p className="mt-1 line-clamp-2 text-sm text-[var(--muted)]">{project.description}</p>
                  ) : null}
                </CardBody>
              </Card>
            </Link>
          </li>
        ))}
      </ul>

      {!isLoading && !data?.length ? (
        <p className="text-sm text-[var(--muted)]">Пока нет проектов — создайте первый.</p>
      ) : null}
    </div>
  );
}