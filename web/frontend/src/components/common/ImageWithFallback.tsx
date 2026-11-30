import React, { useState } from 'react';

const basePath = (((import.meta as any).env?.BASE_URL as string) || '/').replace(/\/+$/, '');
export const resolveAssetUrl = (url?: string): string => {
  if (!url) return '';
  if (url.startsWith('http://') || url.startsWith('https://') || url.startsWith('data:')) return url;
  const clean = url.startsWith('/') ? url : `/${url}`;
  return `${basePath}${clean}`;
};

interface ImageWithFallbackProps extends React.ImgHTMLAttributes<HTMLImageElement> {
  fallbackSrc?: string;
  fallbackText?: string;
  containerClassName?: string;
}

export const ImageWithFallback: React.FC<ImageWithFallbackProps> = ({
  src,
  alt = '',
  fallbackSrc = '/images/fallback/cyber_fallback.svg',
  fallbackText = 'IMAGE TELEMETRY UNAVAILABLE',
  className = '',
  containerClassName = '',
  ...rest
}) => {
  const [hasError, setHasError] = useState(false);
  const [isLoading, setIsLoading] = useState(true);

  const resolvedSrc = resolveAssetUrl(src);
  const resolvedFallback = resolveAssetUrl(fallbackSrc);

  const handleError = () => {
    setHasError(true);
    setIsLoading(false);
  };

  const handleLoad = () => {
    setIsLoading(false);
  };

  return (
    <div className={`relative overflow-hidden bg-black/60 ${containerClassName}`}>
      {isLoading && (
        <div className="absolute inset-0 bg-black/80 backdrop-blur-xs flex items-center justify-center animate-pulse z-10">
          <span className="text-[10px] font-mono text-white tracking-wider">RESOLVING SENSOR FEED...</span>
        </div>
      )}

      {hasError ? (
        resolvedFallback ? (
          <img
            src={resolvedFallback}
            alt={alt || fallbackText}
            className={`w-full h-full object-cover ${className}`}
            {...rest}
          />
        ) : (
          <div className="w-full h-full flex flex-col items-center justify-center p-4 bg-white/5 border border-white/20 text-center">
            <span className="text-[10px] font-hud text-white uppercase tracking-widest">{fallbackText}</span>
            <span className="text-[9px] font-mono text-gray-400 mt-1">TELEMETRY OFFLINE</span>
          </div>
        )
      ) : (
        <img
          src={resolvedSrc}
          alt={alt}
          onError={handleError}
          onLoad={handleLoad}
          className={`${className} transition-opacity duration-300 ${isLoading ? 'opacity-0' : 'opacity-100'}`}
          {...rest}
        />
      )}
    </div>
  );
};
