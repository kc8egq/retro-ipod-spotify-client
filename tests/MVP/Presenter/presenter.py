class Presenter:
    def __init__(self,model,view):
        self.model = model
        self.view = view
        self.view.set_greet_command(self.on_greet)
    
    def on_greet(self):
        name = self.view.get_name()
        self.model.set_name(name)
        greeting = self.model.get_greeting()
        self.view.set_greeting(greeting)