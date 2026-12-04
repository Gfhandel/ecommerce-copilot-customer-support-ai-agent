from enum import Enum


class OrderStatus(str, Enum):
    PROCESSING = "PROCESSING"
    SHIPPED = "SHIPPED"
    IN_TRANSIT = "IN_TRANSIT"
    DELIVERED = "DELIVERED"
    PARTIALLY_REFUNDED = "PARTIALLY_REFUNDED"
    REFUNDED = "REFUNDED"


class OrderCarrier(str, Enum):
    FEDEX = "FedEx"
    UPS = "UPS"
    DHL = "DHL"
    USPS = "USPS"
