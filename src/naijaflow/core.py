import asyncio
import copy
import logging
import random
from functools import wraps
from typing import Any, Dict, Generic, List, Optional, Type, TypeVar, NamedTuple

from pydantic import BaseModel, ValidationError

TCargo = TypeVar("TCargo", bound=Dict[str, Any])
TPassengers = TypeVar("TPassengers", bound=Dict[str, Any])


class Vehicle(Generic[TCargo, TPassengers]):
    """
    A state container that carries data through the Expressway.

    - `cargo` is shared, global state (e.g., db connections, API clients).
    - `passengers` is local, isolated state that is deep-copied on branches.
    - `plate_number` is a unique ID for tracing a Vehicle's journey.
    """
    __slots__ = ['cargo', 'passengers', 'plate_number']

    def __init__(self, cargo: TCargo, passengers: TPassengers, plate_number: str = "Root"):
        self.cargo = cargo
        self.passengers = passengers
        self.plate_number = plate_number

    def divert(self, new_passengers_data: Optional[Dict] = None) -> 'Vehicle[TCargo, TPassengers]':
        """
        Creates a new Vehicle for a branching path with isolated passenger state.
        """
        new_passengers = copy.deepcopy(self.passengers)
        
        if isinstance(new_passengers, dict) and new_passengers_data:
            new_passengers.update(new_passengers_data)
        elif isinstance(new_passengers, BaseModel) and new_passengers_data:
            new_passengers = new_passengers.model_copy(update=new_passengers_data)

        new_plate = f"{self.plate_number}.{random.randint(100, 999)}"
        return Vehicle(self.cargo, new_passengers, plate_number=new_plate)


class Movement(NamedTuple):
    route: str
    payload: Optional[Dict[str, Any]] = None


# --- Resilience ---
def no_gree(retries=3, base_delay=1.0):
    """
    A decorator for adding resilience through automatic retries with exponential backoff.

    Args:
        retries (int): The maximum number of attempts.
        base_delay (float): The base delay in seconds for exponential backoff.
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(self, *args, **kwargs):
            for attempt in range(retries):
                try:
                    return await func(self, *args, **kwargs)
                except Exception as e:
                    checkpoint_name = self.__class__.__name__
                    if attempt == retries - 1:
                        log_gist("WAHALA", checkpoint=checkpoint_name, error=str(e))
                        raise e
                    # Exponential backoff with jitter
                    wait = base_delay * (2 ** attempt) + random.uniform(0, 0.1)
                    log_gist("RETRY", checkpoint=checkpoint_name, attempt=attempt + 1, wait=f"{wait:.2f}s")
                    await asyncio.sleep(wait)
        return wrapper
    return decorator


# --- Telemetry ---
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger("NaijaFlow")


def log_gist(event, **kwargs):
    """A structured logger for key workflow events."""
    msg = f"[{event}] " + " ".join([f"{k}={v}" for k, v in kwargs.items()])
    logger.info(msg)


# --- Work Unit ---
class Checkpoint(Generic[TCargo, TPassengers]):
    """
    A single, atomic unit of work within a workflow.
    Subclass this to define custom logic.
    """
    PassengerManifest: Optional[Type[BaseModel]] = None

    def __init__(self):
        self._routes: Dict[str, 'Checkpoint'] = {}
        self._traffic: List[Movement] = []
        self._vehicle: Optional[Vehicle] = None

    @property
    def cargo(self) -> TCargo:
        """Access the vehicle's cargo. Only available inside `process`."""
        if self._vehicle is None:
            # This should not happen in a correctly executed Expressway
            raise AttributeError("cargo is only accessible during a Checkpoint's process execution.")
        return self._vehicle.cargo

    def check_papers(self, vehicle: Vehicle[TCargo, TPassengers]) -> Any:
        if self.PassengerManifest and isinstance(vehicle.passengers, dict):
            try:
                return self.PassengerManifest(**vehicle.passengers)
            except ValidationError as e:
                log_gist("INVALID_PAPERS", plate=vehicle.plate_number, checkpoint=self.__class__.__name__, error=str(e))
                raise e
        return vehicle.passengers

    @no_gree(retries=3)
    async def process(self, papers: Any) -> Any:
        """The core business logic of the checkpoint. Overwrite this in subclasses."""
        return papers

    def release(self, vehicle: Vehicle[TCargo, TPassengers], papers: Any, result: Any) -> None:
        """A hook called after `process` completes successfully."""
        pass

    def send_to(self, route_name: str = "express", payload: Optional[Dict] = None):
        """Directs the vehicle to the next checkpoint(s) after processing."""
        self._traffic.append(Movement(route_name, payload))

    def link(self, route_name: str, next_checkpoint: 'Checkpoint') -> 'Checkpoint':
        """Links this checkpoint to another, defining the workflow graph."""
        self._routes[route_name] = next_checkpoint
        return next_checkpoint

    async def _operate(self, vehicle: Vehicle[TCargo, TPassengers]) -> List[Movement]:
        """Internal method to execute the full lifecycle of the checkpoint."""
        self._traffic = []
        self._vehicle = vehicle
        try:
            log_gist("ENTER", checkpoint=self.__class__.__name__, plate=vehicle.plate_number)
            
            papers = self.check_papers(vehicle)
            result = await self.process(papers)
            self.release(vehicle, papers, result)
            
            log_gist("EXIT", checkpoint=self.__class__.__name__, plate=vehicle.plate_number)
            
            if not self._traffic:
                return [Movement("express", None)]
            return self._traffic
        finally:
            self._vehicle = None


# --- Orchestrator ---
class Expressway(Generic[TCargo, TPassengers]):
    """
    The main orchestrator that executes a workflow defined by linked Checkpoints.
    """
    def __init__(self, start_checkpoint: Checkpoint[TCargo, TPassengers]):
        self.start = start_checkpoint

    async def go(self, initial_cargo: TCargo, initial_passengers: TPassengers):
        """Starts the execution of the workflow."""
        first_vehicle = Vehicle(initial_cargo, initial_passengers)
        queue = [(self.start, first_vehicle)]
        
        while queue:
            current_checkpoint, current_vehicle = queue.pop(0)
            
            movements = await current_checkpoint._operate(current_vehicle)
            
            for move in movements:
                if move.route in current_checkpoint._routes:
                    next_stop = current_checkpoint._routes[move.route]
                    new_vehicle = current_vehicle.divert(move.payload)
                    queue.append((next_stop, new_vehicle))
