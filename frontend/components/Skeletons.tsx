export function CardSkeleton() {
  return (
    <div className="card p-4">
      <div className="flex gap-4">
        <div className="skeleton h-10 w-10" />
        <div className="flex-1 space-y-2.5">
          <div className="skeleton h-3.5 w-1/3" />
          <div className="skeleton h-4 w-4/5" />
          <div className="skeleton h-3 w-2/3" />
          <div className="flex gap-2">
            <div className="skeleton h-5 w-20 rounded-full" />
            <div className="skeleton h-5 w-20 rounded-full" />
            <div className="skeleton h-5 w-20 rounded-full" />
          </div>
        </div>
      </div>
    </div>
  );
}

export function FeedSkeleton({ count = 5 }: { count?: number }) {
  return (
    <div className="space-y-3">
      {Array.from({ length: count }).map((_, i) => (
        <CardSkeleton key={i} />
      ))}
    </div>
  );
}
