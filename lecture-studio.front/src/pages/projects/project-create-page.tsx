import { createProjectSchema, type CreateProjectForm } from '@/features/projects/schemas';
import { useCreateProject } from '@/features/projects/queries';
import { formatApiError } from '@/shared/api/errors';
import { Button } from '@/shared/ui/button';
import { Input } from '@/shared/ui/input';
import { Label } from '@/shared/ui/label';
import { Textarea } from '@/shared/ui/textarea';
import { Alert } from '@/shared/ui/alert';
import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';
import { Link, useNavigate } from 'react-router-dom';

export function ProjectCreatePage() {
  const navigate = useNavigate();
  const createProject = useCreateProject();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<CreateProjectForm>({
    resolver: zodResolver(createProjectSchema),
    defaultValues: { title: '', description: '' },
  });

  const onSubmit = handleSubmit(async (values) => {
    try {
      const project = await createProject.mutateAsync(values);
      navigate(`/projects/${project.id}/setup`);
    } catch {
      // error rendered below
    }
  });

  return (
    <div className="mx-auto max-w-lg space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Новый проект</h1>
        <p className="text-sm text-[var(--muted)]">Краткое название и описание курса или лекции</p>
      </div>
      <form className="space-y-4" onSubmit={(e) => void onSubmit(e)}>
        <div className="space-y-1">
          <Label htmlFor="title">Название</Label>
          <Input id="title" {...register('title')} />
          {errors.title ? <p className="text-xs text-[var(--danger)]">{errors.title.message}</p> : null}
        </div>
        <div className="space-y-1">
          <Label htmlFor="description">Описание</Label>
          <Textarea id="description" {...register('description')} />
        </div>
        {createProject.isError ? (
          <Alert variant="error">{formatApiError(createProject.error)}</Alert>
        ) : null}
        <div className="flex gap-2">
          <Button type="submit" loading={createProject.isPending}>
            Создать
          </Button>
          <Link to="/projects">
            <Button type="button" variant="secondary">
              Отмена
            </Button>
          </Link>
        </div>
      </form>
    </div>
  );
}