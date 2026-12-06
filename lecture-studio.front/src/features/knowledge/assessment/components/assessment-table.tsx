import type { AssessmentBlock } from '@/features/knowledge/assessment/types';
import { usePatchAnalysisBlock } from '@/features/knowledge/assessment/queries';
import { Input } from '@/shared/ui/input';

const scoreKeys = ['structural', 'semantic', 'educational', 'uniqueness'] as const;
const scoreLabels: Record<(typeof scoreKeys)[number], string> = {
  structural: 'Структурность',
  semantic: 'Семантика',
  educational: 'Обучающая ценность',
  uniqueness: 'Уникальность',
};

export function AssessmentTable({
  projectId,
  blocks,
}: {
  projectId: string;
  blocks: readonly AssessmentBlock[];
}) {
  const patchBlock = usePatchAnalysisBlock(projectId);

  return (
    <div className="overflow-x-auto rounded border border-[var(--border)]">
      <table className="min-w-full text-left text-sm">
        <thead className="bg-[var(--background)] text-[var(--muted)]">
          <tr>
            <th className="px-3 py-2 font-medium">Блок</th>
            {scoreKeys.map((key) => (
              <th key={key} className="px-3 py-2 font-medium">
                {scoreLabels[key]}
              </th>
            ))}
            <th className="px-3 py-2 font-medium">Итог</th>
            <th className="px-3 py-2 font-medium">Отобран</th>
          </tr>
        </thead>
        <tbody>
          {blocks.map((block) => (
            <tr key={block.id} className="border-t border-[var(--border)]">
              <td className="px-3 py-2">
                <div className="font-medium">{block.title}</div>
                {block.rationale ? (
                  <span className="text-xs text-[var(--muted)]">{block.rationale}</span>
                ) : null}
              </td>
              {scoreKeys.map((key) => (
                <td key={key} className="px-3 py-2 tabular-nums">
                  {block[key].toFixed(2)}
                </td>
              ))}
              <td className="px-3 py-2 tabular-nums">{block.total.toFixed(2)}</td>
              <td className="px-3 py-2">
                <div className="flex flex-col gap-1">
                  <label className="flex items-center gap-2 text-xs">
                    <input
                      type="checkbox"
                      checked={block.selected}
                      onChange={(e) =>
                        patchBlock.mutate({
                          blockId: block.id,
                          selected: e.target.checked,
                          reason: e.target.checked ? null : block.selectionReason ?? '',
                        })
                      }
                    />
                    {block.selected ? 'Да' : 'Нет'}
                  </label>
                  {!block.selected ? (
                    <Input
                      className="h-8 text-xs"
                      placeholder="Причина исключения"
                      defaultValue={block.selectionReason ?? ''}
                      onBlur={(e) =>
                        patchBlock.mutate({
                          blockId: block.id,
                          selected: false,
                          reason: e.target.value,
                        })
                      }
                    />
                  ) : null}
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}