// Grey bars shown while a page loads.
export default function Skeleton({ lines = 3, height = 16 }: { lines?: number; height?: number }) {
  return (
    <div className="placeholder-glow" role="status" aria-busy="true" aria-label="Loading">
      {Array.from({ length: lines }, (_, i) => (
        <span key={i} className="placeholder col-12 d-block mb-2" style={{ height }} />
      ))}
    </div>
  );
}
