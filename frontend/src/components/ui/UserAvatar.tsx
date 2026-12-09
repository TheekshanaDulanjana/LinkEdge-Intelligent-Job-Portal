'use client';

import { useState } from 'react';
import { User } from 'lucide-react';

/**
 * Profile photo / company logo with a neutral default user icon.
 * Shown when there is no image, or when the image fails to load.
 */
export default function UserAvatar({
  src,
  alt = '',
  className = 'w-10 h-10 rounded-full',
}: {
  src?: string | null;
  alt?: string;
  className?: string;
}) {
  const [failed, setFailed] = useState(false);
  const [lastSrc, setLastSrc] = useState(src);
  if (src !== lastSrc) { setLastSrc(src); setFailed(false); }

  if (src && !failed) {
    // eslint-disable-next-line @next/next/no-img-element
    return <img src={src} alt={alt} onError={() => setFailed(true)} className={`${className} object-cover shrink-0`} />;
  }
  return (
    <span
      role="img"
      aria-label={alt || 'Default profile picture'}
      className={`${className} bg-slate-200 text-slate-500 flex items-center justify-center overflow-hidden shrink-0`}
    >
      <User className="w-1/2 h-1/2" aria-hidden="true" />
    </span>
  );
}
