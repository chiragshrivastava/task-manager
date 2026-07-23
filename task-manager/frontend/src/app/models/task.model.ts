export type TaskStatus = 'Pending' | 'In Progress' | 'Completed';

export interface Task {
  id?: string;
  title: string;
  description: string;
  status: TaskStatus;
  due_date: string; // ISO date string yyyy-mm-dd
  created_at?: string;
  updated_at?: string;
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}
