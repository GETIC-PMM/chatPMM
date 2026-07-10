class ServiceException(Exception): ...


class MongoException(Exception): ...


class ElasticException(Exception): ...


class AzureFunctionError(Exception):
    """Exception raised for errors in the Azure Function.

    Attributes:
        message -- explanation of the error
    """

    def __init__(self, message):
        self.message = message
        super().__init__(self.message)
