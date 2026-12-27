import * as React from 'react'
import { cn } from '../../utils/cn'

export interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  className?: string
}

export const Card: React.FC<React.PropsWithChildren<CardProps>> = ({
  className,
  children,
  ...props
}) => (
  <div className={cn('rounded-xl border border-card border-background/50 bg-card text-card-foreground shadow', className)} {...props}>
    {children}
  </div>
)

export const CardHeader: React.FC<React.PropsWithChildren<CardProps>> = ({
  className,
  children,
  ...props
}) => (
  <div className={cn('flex flex-col space-y-1.5 p-6', className)} {...props}>
    {children}
  </div>
)

export const CardTitle: React.FC<React.PropsWithChildren<CardProps>> = ({
  className,
  children,
  ...props
}) => (
  <h3 className={cn('text-2xl font-semibold leading-none tracking-tight', className)} {...props}>
    {children}
  </h3>
)

export const CardDescription: React.FC<React.PropsWithChildren<CardProps>> = ({
  className,
  children,
  ...props
}) => (
  <p className={cn('text-sm text-muted-foreground', className)} {...props}>
    {children}
  </p>
)

export const CardContent: React.FC<React.PropsWithChildren<CardProps>> = ({
  className,
  children,
  ...props
}) => (
  <div className={cn('p-6 pt-0', className)} {...props}>
    {children}
  </div>
)