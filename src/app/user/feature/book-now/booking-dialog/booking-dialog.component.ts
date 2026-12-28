import { Component, Inject } from '@angular/core';
import { FormControl, FormGroup, Validators } from '@angular/forms';
import { MAT_DIALOG_DATA, MatDialogRef } from '@angular/material/dialog';
import { MatSnackBar } from '@angular/material/snack-bar';
import { BookingService } from '../../services/booking.service';

@Component({
  selector: 'app-booking-dialog',
  templateUrl: './booking-dialog.component.html',
  styleUrls: ['../../login/login.component.scss'],
})
export class BookingDialogComponent {
  // en-CA formats the local date as yyyy-mm-dd, which date inputs need
  today = new Date().toLocaleDateString('en-CA');
  error = '';
  isSending = false;

  bookingForm = new FormGroup({
    pickupDate: new FormControl('', {
      nonNullable: true,
      validators: Validators.required,
    }),
    returnDate: new FormControl('', {
      nonNullable: true,
      validators: Validators.required,
    }),
  });

  constructor(
    private dialogRef: MatDialogRef<BookingDialogComponent>,
    @Inject(MAT_DIALOG_DATA) private adId: number,
    private bookingService: BookingService,
    private snackBar: MatSnackBar
  ) {}

  onSubmit() {
    const { pickupDate, returnDate } = this.bookingForm.getRawValue();
    this.isSending = true;
    this.bookingService.book(this.adId, pickupDate, returnDate).subscribe({
      next: () => {
        this.dialogRef.close();
        this.snackBar.open('Booking Success', 'Close', {
          duration: 5000,
          panelClass: ['snackbar'],
        });
      },
      error: (err) => {
        this.isSending = false;
        this.error = err.error?.message ?? 'Booking failed, please try again';
      },
    });
  }
}
