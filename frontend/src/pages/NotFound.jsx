import { EmptyState } from '../components/ui';

export default function NotFound() {
  return (
    <div className="container py-5">
      <EmptyState icon="signpost" title="Page not found" text="The page you are looking for does not exist." actionTo="/" actionLabel="Go home" />
    </div>
  );
}
