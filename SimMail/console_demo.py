from email_app.models import InboxError, User


def check_inbox(user):
    print(f"\n{user.name}'s Inbox:")
    lines = user.check_inbox()
    if not lines:
        print('Your inbox is empty.\n')
        return
    print('\nYour Emails:')
    for line in lines:
        print(line)


def send_email(sender, receiver, subject, body):
    sender.send_email(receiver, subject, body)
    print(f'Email sent from {sender.name} to {receiver.name}!\n')


def read_email(user, index):
    try:
        email = user.read_email(index)
    except InboxError as exc:
        print(f'{exc}\n')
        return
    print(email.format_full_email())


def delete_email(user, index):
    try:
        user.delete_email(index)
    except InboxError as exc:
        print(f'{exc}\n')
        return
    print('Email deleted.\n')


def main():
    tory = User('Tory')
    ramy = User('Ramy')

    send_email(tory, ramy, 'Hello', 'Hi Ramy, just saying hello!')
    send_email(ramy, tory, 'Re: Hello', 'Hi Tory, hope you are fine.')
    check_inbox(ramy)
    read_email(ramy, 1)
    delete_email(ramy, 1)
    check_inbox(ramy)


if __name__ == '__main__':
    main()
