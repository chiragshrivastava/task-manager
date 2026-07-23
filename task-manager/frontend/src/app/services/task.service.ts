import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';
import { PaginatedResponse, Task } from '../models/task.model';

export interface TaskQuery {
  search?: string;
  status?: string;
  page?: number;
  ordering?: string;
}

@Injectable({ providedIn: 'root' })
export class TaskService {
  private base = `${environment.apiUrl}/tasks/`;

  constructor(private http: HttpClient) {}

  list(query: TaskQuery = {}): Observable<PaginatedResponse<Task>> {
    let params = new HttpParams();
    if (query.search) params = params.set('search', query.search);
    if (query.status) params = params.set('status', query.status);
    if (query.page) params = params.set('page', query.page);
    if (query.ordering) params = params.set('ordering', query.ordering);

    return this.http.get<PaginatedResponse<Task>>(this.base, { params });
  }

  create(task: Task): Observable<Task> {
    return this.http.post<Task>(this.base, task);
  }

  update(id: string, task: Task): Observable<Task> {
    return this.http.put<Task>(`${this.base}${id}/`, task);
  }

  delete(id: string): Observable<void> {
    return this.http.delete<void>(`${this.base}${id}/`);
  }
}
