import javax.swing.*;
import java.awt.*;

public class Typetutor {

    public static void main(String[] args) {

        JFrame frame = new JFrame("Swing Type Tutor");
        frame.setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE);
        frame.setSize(1000, 650);

        // Main container using GridBagLayout
        JPanel mainPanel = new JPanel(new GridBagLayout());
        GridBagConstraints gbc = new GridBagConstraints();
        gbc.fill = GridBagConstraints.HORIZONTAL;
        gbc.insets = new Insets(10, 10, 10, 10);

        JTextField display = new JTextField();
        display.setEditable(false);
        display.setFont(new Font("Arial", Font.BOLD, 30));
        display.setHorizontalAlignment(JTextField.LEFT);
        display.setText("Press a key on the keyboard to see it displayed.");

        gbc.gridx = 0;
        gbc.gridy = 0;
        gbc.gridwidth = 1;
        gbc.weightx = 1;
        gbc.weighty = 0;
        mainPanel.add(display, gbc);

        JPanel centerPanel = new JPanel();
        centerPanel.setBackground(Color.WHITE);

        gbc.gridy = 1;
        gbc.weighty = 1; // expands
        gbc.fill = GridBagConstraints.BOTH;
        mainPanel.add(centerPanel, gbc);

        JPanel keyboard = new JPanel(new GridBagLayout());
        GridBagConstraints kbc = new GridBagConstraints();
        kbc.insets = new Insets(5, 5, 5, 5);
        kbc.fill = GridBagConstraints.HORIZONTAL;

        int rowIndex = 0;

        addRow(keyboard, kbc, rowIndex++,
            "~","1","2","3","4","5","6","7","8","9","0","-","+","Backspace"
        );

        addRow(keyboard, kbc, rowIndex++,
            "Tab","Q","W","E","R","T","Y","U","I","O","P","[","]","\\"
        );

        addRow(keyboard, kbc, rowIndex++,
            "CAPS","A","S","D","F","G","H","J","K","L",":","*","Enter", "^"
        );

        addRow(keyboard, kbc, rowIndex++,
            "Shift","Z","X","C","V","B","N","M",",",".","?","", "<", "v", ">"
        );

        kbc.gridy = rowIndex++;
        kbc.gridx = 0;
        kbc.gridwidth = 15;

        JButton space = new JButton("SPACE");
        space.setFont(new Font("Arial", Font.PLAIN, 20));
        space.setPreferredSize(new Dimension(400, 50));

        // Add listener to spacebar
        space.addActionListener(e -> {
            JOptionPane.showMessageDialog(
                null,
                "Space key selected.",
                "Type Tutor",
                JOptionPane.INFORMATION_MESSAGE
            );
        });

        keyboard.add(space, kbc);

        kbc.gridwidth = 1;

        gbc.gridy = 2;
        gbc.weighty = 0;
        gbc.fill = GridBagConstraints.HORIZONTAL;
        mainPanel.add(keyboard, gbc);

        frame.add(mainPanel);
        frame.setVisible(true);
    }

    // Helper method to add a row of buttons
    private static void addRow(
        JPanel panel,
        GridBagConstraints gbc,
        int row,
        String... keys
    ) {
        gbc.gridy = row;

        for (int i = 0; i < keys.length; i++) {
            gbc.gridx = i;

            JButton button = new JButton(keys[i]);
            button.setFont(new Font("Arial", Font.PLAIN, 20));

            // Add popup listener to every key
            button.addActionListener(e -> {
                JOptionPane.showMessageDialog(
                    null,
                    "Calculator not implemented yet",
                    "Error",
                    JOptionPane.ERROR_MESSAGE
                );
            });

            panel.add(button, gbc);
        }
    }
}
