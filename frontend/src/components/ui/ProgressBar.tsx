import React from 'react';

export const ProgressBar: React.FC<{
  value: number;
  label?: string;
  showPercentage?: boolean;
  size?: 'sm' | 'md';
}> = ({ value, label, showPercentage = true, size = 'md' }) => {
  const clamped = Math.max(0, Math.min(100, Math.round(value)));
  const heightClass = size === 'sm' ? 'h-1.5' : 'h-2.5';

  return (
    <div className="w-full">
      {(label || showPercentage) && (
        <div className="mb-1.5 flex items-center justify-between text-xs font-medium text-ink-secondary">
          <span>{label ?? 'Progress'}</span>
          {showPercentage && <span className="tabular-nums text-ink">{clamped}%</span>}
        </div>
      )}
      <div
        role="progressbar"
        aria-valuenow={clamped}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={label ?? 'Course completion progress'}
        className={`w-full overflow-hidden rounded-full bg-subtle ${heightClass}`}
      >
        <div
          className={`rounded-full bg-accent transition-all duration-300 ${heightClass}`}
          style={{ width: `${clamped}%` }}
        />
      </div>
    </div>
  );
};
