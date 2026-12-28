import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';

export interface AdminAdInterface {
  adId: number;
  title: string;
  rate: number;
  duration: string;
  status: number;
  username: string;
}

export interface AdminUserInterface {
  userId: number;
  username: string;
  email: string;
  mobile: string;
  isActive: boolean;
}

@Injectable({
  providedIn: 'root',
})
export class AdminService {
  constructor(private http: HttpClient) {}

  fetchAds() {
    return this.http.get<AdminAdInterface[]>(
      'http://localhost:5000/api/admin/ads'
    );
  }

  fetchUsers() {
    return this.http.get<AdminUserInterface[]>(
      'http://localhost:5000/api/admin/users'
    );
  }

  setAdStatus(advertise_id: number, code: number) {
    return this.http.post('http://localhost:5000/api/hide', {
      advertise_id,
      code,
    });
  }

  deleteAd(adId: number) {
    return this.http.delete(`http://localhost:5000/api/delete/ad/${adId}`);
  }

  setUserStatus(userId: number, isActive: boolean) {
    return this.http.post('http://localhost:5000/api/admin/user-status', {
      userId,
      isActive,
    });
  }
}
