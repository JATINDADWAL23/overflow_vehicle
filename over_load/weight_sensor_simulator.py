import random
import time

def get_vehicle_weight():
    """
    Simulate fetching the vehicle weight.
    Returns an integer representing the weight in kg.
    """
    # Random simulated weight between 8000 kg and 12000 kg
    weight = random.randint(8000, 12000)
    return weight

if __name__ == "__main__":
    # For testing: print simulated weights continuously
    while True:
        weight = get_vehicle_weight()
        print(f"Simulated vehicle weight: {weight} kg")
        time.sleep(5)
