import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { BookingInterface } from '../interfaces/booking.interface';

@Injectable({
  providedIn: 'root',
})
export class BookingService {
  constructor(private http: HttpClient) {}

  book(adId: number, pickupDate: string, returnDate: string) {
    const url = 'http://localhost:5000/api/book';
    return this.http.post(url, { adId, pickupDate, returnDate });
  }

  fetchBookings() {
    const url = 'http://localhost:5000/api/get/bookings';
    return this.http.get<BookingInterface[]>(url);
  }

  cancel(reservationId: number) {
    const url = 'http://localhost:5000/api/cancel-booking';
    return this.http.post(url, { reservationId });
  }
}
