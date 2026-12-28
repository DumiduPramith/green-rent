export interface BookingInterface {
  reservationId: number;
  adId: number;
  title: string;
  pickupDate: string;
  returnDate: string;
  isCancelled: boolean;
  renterName: string;
  renterMobile: string;
  isReceived: boolean;
  canCancel: boolean;
}
