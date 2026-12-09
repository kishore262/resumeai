import { useCallback, useEffect, useState } from 'react';
import api, { errorMessage } from '../api/client';

/** GET `url` on mount (and when `url` changes). Returns {data, loading, error, reload, setData}. */
export default function useApi(url, { skip = false } = {}) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(!skip);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    if (!url || skip) return;
    setLoading(true);
    setError('');
    try {
      const res = await api.get(url);
      setData(res.data);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [url, skip]);

  useEffect(() => {
    load();
  }, [load]);

  return { data, loading, error, reload: load, setData };
}
